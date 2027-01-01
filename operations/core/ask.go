package core

import (
	"context"
	"errors"
	"slices"
	"strings"
	"time"

	"example.org/aimee/query"
)

const (
	handed      = 5           // notes that the model gets at most
	longestPart = 2000        // characters of each note
	patience    = time.Minute // for everything that one question needs
	unknown     = "I don't know"
)

// Reply is the answer to a question. Given holds what the model got, or would have got: at most five
// notes, long ones shortened.
type Reply struct {
	Known   bool // there is an answer, and at least one source for it
	Answer  string
	Sources []Proof
	Given   []Note
	Query   string // what the model searched for besides, or ""
}

// Proof is a note that supports an answer, with words that really stand in it.
type Proof struct{ Name, Title, Quote string }

// CanAnswer reports whether there is a model to ask.
func (a *Aimee) CanAnswer() bool { return a.model != nil }

// Ask answers a question from the notes of one owner. The errors are ErrNoModel, ErrEnough, and
// *query.Error for a question that is too long. With the first two, the Reply still has the notes.
func (a *Aimee) Ask(ctx context.Context, owner Owner, question string) (Reply, error) {
	if a.model == nil {
		return Reply{}, ErrNoModel
	}
	ctx, cancel := context.WithTimeout(ctx, patience)
	defer cancel()
	today := a.clock().Format("2006-01-02")
	if err := a.tally.Begin(today, a.limit); err != nil {
		if !errors.Is(err, ErrEnough) {
			return Reply{}, err
		}
		given, problem := a.give(ctx, owner, question, nil)
		return Reply{Given: given}, errors.Join(problem, err)
	}

	var cost Cost
	reply := Reply{Answer: unknown}
	text, dated := a.byDate(ctx, owner, question, today, &cost)
	given, err := a.give(ctx, owner, question, dated)
	if err != nil {
		return Reply{}, err
	}
	reply.Query, reply.Given = text, given
	if len(given) > 0 {
		draft, more, err := a.model.Answer(ctx, question, given)
		cost.add(more)
		if err != nil {
			return reply, err
		}
		reply.accept(draft)
	}
	return reply, a.tally.End(today, reply.Known, cost)
}

// accept takes over a draft if at least one of its sources holds. Otherwise, the answer stays unknown.
func (r *Reply) accept(draft Draft) {
	proofs := check(draft.Sources, r.Given)
	answer := strings.Join(strings.Fields(draft.Answer), " ")
	if len(proofs) > 0 && answer != "" && !strings.HasPrefix(answer, unknown) {
		r.Known, r.Answer, r.Sources = true, answer, proofs
	}
}

// check keeps only sources that exist: the model got this note, and the quote stands in it.
func check(claims []Claim, given []Note) []Proof {
	var proofs []Proof
	for _, claim := range claims {
		if claim.Note < 1 || claim.Note > len(given) {
			continue
		}
		note := given[claim.Note-1]
		if contains(note.Title+"\n"+note.Text, claim.Quote) {
			proofs = append(proofs, Proof{note.Name, note.Title, strings.Join(strings.Fields(claim.Quote), " ")})
		}
	}
	return proofs
}

// contains reports whether the words of the quote stand in the text, one after the other.
// Capitals, spaces and the signs around a word may differ.
func contains(text, quote string) bool {
	all, wanted := query.Split(text), query.Split(quote)
	for i := 0; len(wanted) > 0 && i+len(wanted) <= len(all); i++ {
		if slices.Equal(all[i:i+len(wanted)], wanted) {
			return true
		}
	}
	return false
}

// byDate lets the model write a query, because a search by meaning knows no dates. A query that the
// parser refuses, or that names no date, is dropped: the question itself is searched for in any case.
func (a *Aimee) byDate(ctx context.Context, owner Owner, question, today string, cost *Cost) (string, []Hit) {
	text, more, err := a.model.Query(ctx, question, today)
	cost.add(more)
	if err != nil {
		return "", nil
	}
	node, err := query.Parse(text)
	if err != nil || !query.Dated(node) {
		return "", nil
	}
	hits, err := a.ways.Find(ctx, owner, "", text)
	if err != nil {
		return "", nil
	}
	return text, hits
}

// Fitting returns the notes that fit the question itself best, at most as many as the model gets.
// It asks no language model. Without the search by meaning, the words decide alone.
func (a *Aimee) Fitting(ctx context.Context, owner Owner, question string) ([]Hit, error) {
	hits, err := a.ways.Find(ctx, owner, "both", question)
	if errors.Is(err, ErrNoMeaning) || errors.Is(err, ErrUnknown) {
		hits, err = a.ways.Find(ctx, owner, "words", question)
	}
	return hits[:min(len(hits), handed)], err
}

// give chooses the notes for the model: first those that the query and the question have both found,
// then the rest of the query, then the rest of the question.
func (a *Aimee) give(ctx context.Context, owner Owner, question string, chosen []Hit) ([]Note, error) {
	hits, err := a.Fitting(ctx, owner, question)
	if err != nil {
		return nil, err
	}
	twice := slices.DeleteFunc(slices.Clone(hits), func(h Hit) bool { return !among(chosen, h) })
	var picked []Hit
	for _, hit := range slices.Concat(twice, chosen, hits) {
		if len(picked) < handed && !among(picked, hit) {
			picked = append(picked, hit)
		}
	}
	var notes []Note
	for _, hit := range picked {
		note, err := a.notes.Get(owner, hit.Source)
		if err != nil {
			continue // deleted since the search
		}
		note.Text = part(note.Text, hit.Excerpt)
		notes = append(notes, note)
	}
	return notes, nil
}

func among(hits []Hit, hit Hit) bool {
	return slices.ContainsFunc(hits, func(h Hit) bool { return h.Source == hit.Source })
}

// part cuts a long note down to the surroundings of the place that the search has found.
func part(text, excerpt string) string {
	letters := []rune(text)
	if len(letters) <= longestPart {
		return text
	}
	place := max(0, strings.Index(text, strings.TrimSuffix(excerpt, "…")))
	start := max(0, len([]rune(text[:place]))-longestPart/4)
	return string(letters[start:min(start+longestPart, len(letters))])
}
