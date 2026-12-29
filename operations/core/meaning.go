package core

import (
	"context"
	"errors"
	"io/fs"
	"slices"

	"example.org/aimee/query"
)

// Vector is what a model makes of a text: a row of numbers with the length 1. Texts with a similar
// meaning get vectors that point in a similar direction. Only vectors of the same model can be compared.
type Vector []float32

// Piece is a part of a note with its vector. Start and Length count characters in the text of the note.
type Piece struct {
	Start, Length int
	Vector        Vector
}

// Embedder is a model that turns texts into vectors. If it does not answer, the error is ErrNoMeaning.
type Embedder interface {
	// Model returns the name of the model.
	Model(ctx context.Context) (string, error)
	// Document cuts a note into pieces and returns their vectors, at least one.
	Document(ctx context.Context, title, text string) ([]Piece, error)
	// Question returns the vector of a question.
	Question(ctx context.Context, text string) (Vector, error)
}

// Vectors is a place for the vectors of notes. When a note goes or changes, its vectors go with it.
type Vectors interface {
	// Unlearned returns the notes of all owners that have no vectors from this model.
	Unlearned(model string) ([]Owned, error)
	// Learned stores the vectors of a note in place of older ones. The error is fs.ErrNotExist if the
	// note is gone, or says something else by now.
	Learned(note Owned, model string, pieces []Piece) error
	// Nearest returns the notes of one owner whose pieces are most similar to the vector, best first.
	Nearest(owner Owner, model string, vector Vector, count int) ([]Near, error)
	// Similar returns the notes of one owner that are most similar to the note with this name.
	Similar(owner Owner, name string, count int) ([]Near, error)
}

// Owned is a note together with its owner.
type Owned struct {
	Owner Owner
	Note
}

// Near is a note with its best piece and how similar that is: 1 is the same direction.
type Near struct {
	Note
	Start, Length int
	Score         float64
}

// ErrNoMeaning says that the model does not answer. Words can still be searched for.
var ErrNoMeaning = errors.New("the search by meaning does not answer at the moment")

// Learn gives vectors to the notes that have none from this model, and returns how many got them.
// A note that the model refuses does not stop the others, but the end of ctx does, also in the middle of a note.
func Learn(ctx context.Context, embedder Embedder, vectors Vectors) (int, error) {
	model, err := embedder.Model(ctx)
	if err != nil {
		return 0, err
	}
	notes, err := vectors.Unlearned(model)
	if err != nil {
		return 0, err
	}
	number := 0
	var problems error
	for _, note := range notes {
		pieces, err := embedder.Document(ctx, note.Title, note.Text)
		if errors.Is(err, ErrNoMeaning) {
			return number, errors.Join(problems, err)
		}
		if err == nil {
			err = vectors.Learned(note, model, pieces)
		}
		if errors.Is(err, fs.ErrNotExist) {
			continue // deleted or changed while the model was calculating
		}
		if err != nil {
			problems = errors.Join(problems, err)
			continue
		}
		number++
	}
	return number, problems
}

const (
	nearest = 10 // notes that a search by meaning returns
	counted = 5  // hits of each half that count in Both
	related = 3  // notes that stand beside another one
)

// Meaning finds the notes that are most similar to a question. It always finds some, if there are any.
func Meaning(embedder Embedder, vectors Vectors) Way {
	return func(ctx context.Context, owner Owner, text string) ([]Hit, error) {
		// The same limits as for words, and no answer to a question without any.
		if node, err := query.Sentence(text); node == nil || err != nil {
			return nil, err
		}
		model, err := embedder.Model(ctx)
		if err != nil {
			return nil, err
		}
		vector, err := embedder.Question(ctx, text)
		if err != nil {
			return nil, err
		}
		near, err := vectors.Nearest(owner, model, vector, nearest)
		return hitsOf(near), err
	}
}

func hitsOf(near []Near) []Hit {
	var hits []Hit
	for _, n := range near {
		piece := []rune(n.Text)
		piece = piece[min(n.Start, len(piece)):min(n.Start+n.Length, len(piece))]
		hits = append(hits, Hit{n.Name, n.Title, n.Score, excerpt(string(piece), nil)})
	}
	return hits
}

// AnyWord finds the notes with at least one word of a question. Rare words count most, as in Best.
func AnyWord(source Source) Way {
	return func(ctx context.Context, owner Owner, text string) ([]Hit, error) {
		node, err := query.Sentence(text)
		if node == nil || err != nil {
			return nil, err
		}
		hits, err := ranked(source, owner, node, byScore)
		// A word that stands in every note has the score 0 and says nothing.
		return slices.DeleteFunc(hits, func(h Hit) bool { return h.Score == 0 }), err
	}
}

// Both joins two ways by the places of their hits: a hit in place 1 gets 1/61, in place 2 it gets 1/62,
// and a note that both have found gets the sum. The scores themselves have no common measure.
func Both(first, second Way) Way {
	return func(ctx context.Context, owner Owner, text string) ([]Hit, error) {
		joined := map[string]Hit{}
		for _, way := range []Way{first, second} {
			hits, err := way(ctx, owner, text)
			if err != nil {
				return nil, err
			}
			for place, hit := range hits[:min(len(hits), counted)] {
				hit.Score = 1 / float64(61+place)
				if other, twice := joined[hit.Source]; twice {
					other.Score += hit.Score
					hit = other
				}
				joined[hit.Source] = hit
			}
		}
		var hits []Hit
		for _, hit := range joined {
			hits = append(hits, hit)
		}
		slices.SortFunc(hits, byScore)
		return hits, nil
	}
}
