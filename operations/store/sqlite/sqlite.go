// Package sqlite keeps documents, their words and the users in a SQLite database.
package sqlite

import (
	"database/sql"
	"errors"
	"fmt"
	"io/fs"
	"log/slog"
	"net/url"
	"os"
	"path/filepath"
	"time"

	_ "modernc.org/sqlite" // the driver, under the name "sqlite"

	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/query"
)

// Store is an open database.
type Store struct {
	db    *sql.DB
	clock func() time.Time
}

// The compiler checks that nothing is missing.
var _ core.Notes = (*Store)(nil)

// Open opens the database, makes it if it is missing, and brings its schema up to date.
// Only the account that runs the program can read the file.
// The clock says whether a login is still valid.
func Open(path string, clock func() time.Time) (*Store, error) {
	if err := private(path); err != nil {
		return nil, err
	}
	// These settings hold for every connection that db opens.
	settings := url.Values{
		"_pragma": {"foreign_keys(1)", "busy_timeout(5000)", "journal_mode(WAL)", "secure_delete(1)"},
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

// private takes the file away from everybody else on this computer, before anything is in it.
func private(path string) error {
	file, err := os.OpenFile(path, os.O_CREATE|os.O_RDWR, 0o600)
	if err != nil {
		return err
	}
	return errors.Join(file.Close(), os.Chmod(path, 0o600)) // an older one may be open to all
}

// Close closes the database.
func (s *Store) Close() error { return s.db.Close() }

const fromFolder = `
	INSERT INTO documents (owner, name, title, text, date) VALUES (?, ?, ?, ?, ?)
	ON CONFLICT (owner, name) DO UPDATE
	SET title = excluded.title, text = excluded.text, date = excluded.date
	WHERE origin = 'folder'
	RETURNING id`

const fromNetwork = `
	INSERT INTO documents (owner, name, title, text, date, origin) VALUES (?, ?, ?, ?, ?, 'network')
	ON CONFLICT (owner, name) DO NOTHING
	RETURNING id`

// Put keeps the contract of core.Writer.
func (s *Store) Put(owner core.Owner, d *document.Document) error {
	old, err := s.Get(owner, d.Name())
	if err == nil && old.Title == d.Title() && old.Text == d.Text() {
		return nil // nothing has changed since the last start
	}
	return s.insert(fromFolder, owner, d)
}

// Insert keeps the contract of core.Writer.
func (s *Store) Insert(owner core.Owner, d *document.Document) error {
	return s.insert(fromNetwork, owner, d)
}

// insert writes the document and its words in one transaction, so that no search sees half of it.
func (s *Store) insert(statement string, owner core.Owner, d *document.Document) error {
	defer s.wipe()
	tx, err := s.db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback() // does nothing after a Commit

	var id int64
	date := query.DateOf(d.Name())
	err = tx.QueryRow(statement, owner, d.Name(), d.Title(), d.Text(),
		sql.NullString{String: date, Valid: date != ""}).Scan(&id)
	if errors.Is(err, sql.ErrNoRows) {
		return fmt.Errorf("note %q: %w", d.Name(), fs.ErrExist)
	}
	if err != nil {
		return err
	}
	// What was calculated from the old text goes with it.
	for _, table := range []string{"words", "vectors"} {
		if _, err := tx.Exec("DELETE FROM "+table+" WHERE document_id = ?", id); err != nil {
			return err
		}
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
func (s *Store) Delete(owner core.Owner, name string) error {
	defer s.wipe()
	_, err := s.db.Exec("DELETE FROM documents WHERE owner = ? AND name = ?", owner, name)
	return err
}

// Remove keeps the contract of core.Remover.
func (s *Store) Remove(owner core.Owner, name string) (core.Note, error) {
	defer s.wipe()
	note := core.Note{Name: name}
	err := s.db.QueryRow(`DELETE FROM documents WHERE owner = ? AND name = ? AND origin = 'network'
		RETURNING title, text`, owner, name).Scan(&note.Title, &note.Text)
	if !errors.Is(err, sql.ErrNoRows) {
		return note, err
	}
	if _, err := s.Get(owner, name); err != nil {
		return core.Note{}, err
	}
	return core.Note{}, core.ErrHasFile
}

// wipe empties the log of changes beside the database, because it still has the old pages. While
// somebody else reads, SQLite cannot empty it. Then the next change does, or the end of the program.
func (s *Store) wipe() {
	var busy, pages, moved int
	if err := s.db.QueryRow("PRAGMA wal_checkpoint(TRUNCATE)").Scan(&busy, &pages, &moved); err != nil {
		slog.Warn("the log of changes is not empty", "error", err)
	}
}

// GiveFolder says to whom the folder of notes belongs. Notes from the time before there were owners
// go to the same person. Notes that somebody else once had from the folder go away.
func (s *Store) GiveFolder(owner core.Owner) error {
	defer s.wipe()
	tx, err := s.db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback()
	if _, err := tx.Exec("UPDATE documents SET owner = ? WHERE owner IS NULL", owner); err != nil {
		return err
	}
	if _, err := tx.Exec("DELETE FROM documents WHERE origin = 'folder' AND owner <> ?", owner); err != nil {
		return err
	}
	return tx.Commit()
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
