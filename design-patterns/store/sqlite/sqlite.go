// Package sqlite keeps documents, their words and the users in a SQLite database.
package sqlite

import (
	"database/sql"
	"errors"
	"fmt"
	"io/fs"
	"net/url"
	"path/filepath"
	"time"

	_ "modernc.org/sqlite" // the driver, under the name "sqlite"

	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/store"
)

// Store is an open database.
type Store struct {
	db    *sql.DB
	clock func() time.Time
}

// The compiler checks that nothing is missing.
var (
	_ store.Reader  = (*Store)(nil)
	_ store.Writer  = (*Store)(nil)
	_ store.Remover = (*Store)(nil)
)

// Open opens the database, makes it if it is missing, and brings its schema up to date.
// The clock says which day it is when a note is added, and whether a login is still valid.
func Open(path string, clock func() time.Time) (*Store, error) {
	// These settings hold for every connection that db opens.
	settings := url.Values{
		"_pragma": {"foreign_keys(1)", "busy_timeout(5000)", "journal_mode(WAL)"},
		"_txlock": {"immediate"}, // a transaction takes the lock for writing at its start
	}
	name := (&url.URL{Path: filepath.ToSlash(path)}).EscapedPath()
	db, err := sql.Open("sqlite", "file:"+name+"?"+settings.Encode())
	if err != nil {
		return nil, err
	}
	if err := migrate(db); err != nil {
		return nil, errors.Join(err, db.Close())
	}
	return &Store{db, clock}, nil
}

// Close closes the database.
func (s *Store) Close() error { return s.db.Close() }

const fromFolder = `
	INSERT INTO documents (name, title, text, date) VALUES (?, ?, ?, ?)
	ON CONFLICT (name) DO UPDATE
	SET title = excluded.title, text = excluded.text, date = excluded.date
	WHERE origin = 'folder'
	RETURNING id`

const fromNetwork = `
	INSERT INTO documents (name, title, text, date, origin) VALUES (?, ?, ?, ?, 'network')
	ON CONFLICT (name) DO NOTHING
	RETURNING id`

// Put keeps the contract of store.Writer.
func (s *Store) Put(d *document.Document) error {
	return store.Write(d, func(d *document.Document) error {
		old, err := s.Get(d.Name())
		if err == nil && old.Title == d.Title() && old.Text == d.Text() {
			return nil // nothing has changed since the last start
		}
		return s.insert(fromFolder, d)
	})
}

// Add keeps the contract of store.Writer.
func (s *Store) Add(title, text string) (string, error) {
	return store.Add(s.clock(), title, text, func(d *document.Document) error { return s.insert(fromNetwork, d) })
}

// insert writes the document and its words in one transaction, so that no search sees half of it.
func (s *Store) insert(statement string, d *document.Document) error {
	tx, err := s.db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback() // does nothing after a Commit

	var id int64
	date := query.DateOf(d.Name())
	err = tx.QueryRow(statement, d.Name(), d.Title(), d.Text(), sql.NullString{String: date, Valid: date != ""}).Scan(&id)
	if errors.Is(err, sql.ErrNoRows) {
		return fmt.Errorf("note %q: %w", d.Name(), fs.ErrExist)
	}
	if err != nil {
		return err
	}
	if _, err := tx.Exec("DELETE FROM words WHERE document_id = ?", id); err != nil {
		return err
	}
	insert, err := tx.Prepare("INSERT INTO words (word, document_id, count) VALUES (?, ?, ?)")
	if err != nil {
		return err
	}
	defer insert.Close()
	for word, count := range d.Counts() {
		if _, err := insert.Exec(word, id, count); err != nil {
			return err
		}
	}
	return tx.Commit()
}

// Delete removes a document, and its words with it.
func (s *Store) Delete(name string) error {
	_, err := s.db.Exec("DELETE FROM documents WHERE name = ?", name)
	return err
}

// Remove keeps the contract of store.Remover.
func (s *Store) Remove(name string) (store.Note, error) {
	note := store.Note{Name: name}
	err := s.db.QueryRow("DELETE FROM documents WHERE name = ? AND origin = 'network' RETURNING title, text", name).
		Scan(&note.Title, &note.Text)
	if !errors.Is(err, sql.ErrNoRows) {
		return note, err
	}
	if _, err := s.Get(name); err != nil {
		return store.Note{}, err
	}
	return store.Note{}, store.ErrHasFile
}

// Restore keeps the contract of store.Remover.
func (s *Store) Restore(note store.Note) error {
	return store.Restore(note, func(d *document.Document) error { return s.insert(fromNetwork, d) })
}

// Files returns the names of the documents that came from the folder.
func (s *Store) Files() ([]string, error) {
	rows, err := s.db.Query("SELECT name FROM documents WHERE origin = 'folder' ORDER BY name")
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var names []string
	for rows.Next() {
		var name string
		if err := rows.Scan(&name); err != nil {
			return nil, err
		}
		names = append(names, name)
	}
	return names, rows.Err()
}

// Len returns the number of documents.
func (s *Store) Len() (int, error) {
	var number int
	err := s.db.QueryRow("SELECT count(*) FROM documents").Scan(&number)
	return number, err
}
