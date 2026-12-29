package store

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"io/fs"

	"example.org/aimee/query"
)

// Note is one stored document. The text is without the title.
type Note struct{ Name, Title, Text string }

// Get returns one document. The error is fs.ErrNotExist if there is none.
func (s *Store) Get(name string) (Note, error) {
	note := Note{Name: name}
	err := s.db.QueryRow("SELECT title, text FROM documents WHERE name = ?", name).Scan(&note.Title, &note.Text)
	if errors.Is(err, sql.ErrNoRows) {
		return Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	return note, err
}

// Matches is what the store knows about the answer to a query. It says nothing about the order.
type Matches struct {
	Found     []Match
	Documents int            // the number of all documents
	With      map[string]int // for each wanted word, the number of documents with it
}

// Match is one document that matches.
type Match struct {
	Note
	Shares map[string]float64 // for each wanted word, its share of the document's words
}

// Matches returns the documents that match the query, in no particular order.
func (s *Store) Matches(node query.Node) (Matches, error) {
	matches := Matches{With: map[string]int{}}
	// All questions of one search see the same state of the database.
	tx, err := s.db.BeginTx(context.Background(), &sql.TxOptions{ReadOnly: true})
	if err != nil {
		return matches, err
	}
	defer tx.Rollback()

	if err := tx.QueryRow("SELECT count(*) FROM documents").Scan(&matches.Documents); err != nil {
		return matches, err
	}
	shares := map[string]map[int64]float64{} // for each word, by the id of the document
	for _, word := range query.Wanted(node) {
		if shares[word], err = sharesOf(tx, word); err != nil {
			return matches, err
		}
		matches.With[word] = len(shares[word])
	}
	condition, values := query.ToSQL(node)
	rows, err := tx.Query("SELECT id, name, title, text FROM documents WHERE "+condition, values...)
	if err != nil {
		return matches, err
	}
	defer rows.Close()
	for rows.Next() {
		var id int64
		match := Match{Shares: map[string]float64{}}
		if err := rows.Scan(&id, &match.Name, &match.Title, &match.Text); err != nil {
			return matches, err
		}
		for word, found := range shares {
			match.Shares[word] = found[id]
		}
		matches.Found = append(matches.Found, match)
	}
	return matches, rows.Err()
}

// For each document with the word: its share of the document's words.
const sharesOfWord = `
	SELECT document_id,
		1.0 * count / (SELECT sum(count) FROM words AS every WHERE every.document_id = words.document_id)
	FROM words WHERE word = ?`

func sharesOf(tx *sql.Tx, word string) (map[int64]float64, error) {
	rows, err := tx.Query(sharesOfWord, word)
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
