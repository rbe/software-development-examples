package sqlite

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"io/fs"

	"example.org/aimee/core"
	"example.org/aimee/query"
)

// Get keeps the contract of core.Reader.
func (s *Store) Get(owner core.Owner, name string) (core.Note, error) {
	note := core.Note{Name: name}
	err := s.db.QueryRow("SELECT title, text FROM documents WHERE owner = ? AND name = ?", owner, name).
		Scan(&note.Title, &note.Text)
	if errors.Is(err, sql.ErrNoRows) {
		return core.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	return note, err
}

// Matches keeps the contract of core.Reader.
func (s *Store) Matches(owner core.Owner, node query.Node) (core.Matches, error) {
	matches := core.Matches{With: map[string]int{}}
	// All questions of one search see the same state of the database.
	tx, err := s.db.BeginTx(context.Background(), &sql.TxOptions{ReadOnly: true})
	if err != nil {
		return matches, err
	}
	defer tx.Rollback()

	if err := tx.QueryRow("SELECT count(*) FROM documents WHERE owner = ?", owner).Scan(&matches.Documents); err != nil {
		return matches, err
	}
	shares := map[string]map[int64]float64{} // for each word, by the id of the document
	for _, word := range query.Wanted(node) {
		if shares[word], err = sharesOf(tx, owner, word); err != nil {
			return matches, err
		}
		matches.With[word] = len(shares[word])
	}
	condition, values := toSQL(node)
	rows, err := tx.Query("SELECT id, name, title, text FROM documents WHERE owner = ? AND ("+condition+")",
		append([]any{owner}, values...)...)
	if err != nil {
		return matches, err
	}
	defer rows.Close()
	for rows.Next() {
		var id int64
		match := core.Match{Shares: map[string]float64{}}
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

// For each document of the owner with the word: its share of the document's words.
const sharesOfWord = `
	SELECT document_id,
		1.0 * count / (SELECT sum(count) FROM words AS every WHERE every.document_id = words.document_id)
	FROM words JOIN documents ON documents.id = document_id
	WHERE word = ? AND owner = ?`

func sharesOf(tx *sql.Tx, owner core.Owner, word string) (map[int64]float64, error) {
	rows, err := tx.Query(sharesOfWord, word, owner)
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
