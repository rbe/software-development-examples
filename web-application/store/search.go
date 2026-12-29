package store

import (
	"cmp"
	"context"
	"database/sql"
	"errors"
	"fmt"
	"io/fs"
	"math"
	"slices"

	"example.org/aimee/api"
	"example.org/aimee/query"
)

// Get returns one document. The error is fs.ErrNotExist if there is none.
func (s *Store) Get(name string) (api.Note, error) {
	note := api.Note{Name: name}
	err := s.db.QueryRow("SELECT title, text FROM documents WHERE name = ?", name).Scan(&note.Title, &note.Text)
	if errors.Is(err, sql.ErrNoRows) {
		return api.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	return note, err
}

// Search returns a hit for each document that matches, the best first, like order in ranking.py.
func (s *Store) Search(node query.Node) ([]api.Hit, error) {
	// All questions of one search see the same state of the database.
	tx, err := s.db.BeginTx(context.Background(), &sql.TxOptions{ReadOnly: true})
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()

	words := query.Wanted(node)
	scores, err := scoresOf(tx, words)
	if err != nil {
		return nil, err
	}
	condition, values := query.ToSQL(node)
	rows, err := tx.Query("SELECT id, name, title, text FROM documents WHERE "+condition, values...)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var hits []api.Hit
	for rows.Next() {
		var id int64
		var hit api.Hit
		var text string
		if err := rows.Scan(&id, &hit.Source, &hit.Title, &text); err != nil {
			return nil, err
		}
		hit.Score, hit.Excerpt = scores[id], excerpt(text, words)
		hits = append(hits, hit)
	}
	slices.SortFunc(hits, func(a, b api.Hit) int {
		return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.Source, b.Source))
	})
	for i := range hits {
		hits[i].Score = math.Round(hits[i].Score*1e4) / 1e4
	}
	return hits, rows.Err()
}

// For each document with the word: its share of the document's words.
const shares = `
	SELECT document_id,
		1.0 * count / (SELECT sum(count) FROM words AS every WHERE every.document_id = words.document_id)
	FROM words WHERE word = ?`

// scoresOf adds up TF-IDF for the words, by the id of the document.
func scoresOf(tx *sql.Tx, words []string) (map[int64]float64, error) {
	var documents int
	if err := tx.QueryRow("SELECT count(*) FROM documents").Scan(&documents); err != nil {
		return nil, err
	}
	scores := map[int64]float64{}
	for _, word := range words {
		found, err := sharesOf(tx, word)
		if err != nil {
			return nil, err
		}
		for id, share := range found {
			scores[id] += share * math.Log(float64(documents)/float64(len(found)))
		}
	}
	return scores, nil
}

func sharesOf(tx *sql.Tx, word string) (map[int64]float64, error) {
	rows, err := tx.Query(shares, word)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	found := map[int64]float64{}
	for rows.Next() {
		var id int64
		var share float64
		if err := rows.Scan(&id, &share); err != nil {
			return nil, err
		}
		found[id] = share
	}
	return found, rows.Err()
}
