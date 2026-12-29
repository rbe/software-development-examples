// Package store keeps documents and their words in a SQLite database.
package store

import (
	"database/sql"
	"errors"
	"fmt"
	"io/fs"
	"net/url"
	"path/filepath"
	"strings"
	"time"

	_ "modernc.org/sqlite" // the driver, under the name "sqlite"

	"example.org/aimee/document"
	"example.org/aimee/query"
)

// Store is an open database. Several goroutines may use it at once.
type Store struct{ db *sql.DB }

// Open opens the database, makes it if it is missing, and brings its schema up to date.
func Open(path string) (*Store, error) {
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
	return &Store{db}, nil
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

// Put stores a document from the folder, or replaces its older version. The document must be
// indexed. Afterwards it is searchable, or it has failed and Put returns its problem.
// That is fs.ErrExist if the name belongs to a note that came over the network.
func (s *Store) Put(d *document.Document) error {
	old, err := s.Get(d.Name())
	if err == nil && old.Title == d.Title() && old.Text == d.Text() {
		d.Stored() // nothing has changed since the last start
		return nil
	}
	return s.write(fromFolder, d)
}

// Add stores a note under today's date and its title, and returns its name.
// The title must come from document.CleanTitle, and the text must be in UTF-8.
func (s *Store) Add(title, text string) (string, error) {
	first := document.FileName(time.Now().Format("2006-01-02"), title)
	name := first
	for number := 2; ; number++ {
		d := document.Start(name)
		d.Read(title + "\n\n" + text)
		d.Index()
		err := s.write(fromNetwork, d)
		if !errors.Is(err, fs.ErrExist) {
			return name, err
		}
		name = fmt.Sprintf("%s-%d.txt", strings.TrimSuffix(first, ".txt"), number)
	}
}

// write stores an indexed document and moves it to its next state.
func (s *Store) write(statement string, d *document.Document) error {
	if d.State() != document.Indexed {
		panic(fmt.Sprintf("store: document %s is %s and not indexed", d.Name(), d.State()))
	}
	if err := s.insert(statement, d); err != nil {
		d.Fail(err)
		return err
	}
	d.Stored()
	return nil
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

// Delete removes a document, and its words with it. A name that is not there is no error.
func (s *Store) Delete(name string) error {
	_, err := s.db.Exec("DELETE FROM documents WHERE name = ?", name)
	return err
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
