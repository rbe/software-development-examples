// Package store says what Aimee expects of a place for notes. It holds no notes itself: the packages
// store/sqlite and store/memory do, and store/storetest checks that they keep the contract.
package store

import (
	"errors"

	"example.org/aimee/document"
	"example.org/aimee/query"
)

// Reader finds and shows notes. Several goroutines may use it at once.
type Reader interface {
	// Matches returns the documents that match the query, in no particular order.
	Matches(node query.Node) (Matches, error)
	// Get returns one note. The error is fs.ErrNotExist if there is none.
	Get(name string) (Note, error)
}

// Writer changes what a Reader finds. Several goroutines may use it at once.
type Writer interface {
	// Put stores a document from the folder, or replaces its older version. The document must
	// be indexed. Afterwards it is searchable, or it has failed and Put returns its problem.
	// That is fs.ErrExist if the name belongs to a note from Add with another content.
	Put(d *document.Document) error
	// Add stores a note under today's date and its title, and returns its name. It never
	// replaces a note. The title must come from document.CleanTitle, the text must be in UTF-8.
	Add(title, text string) (name string, err error)
	// Delete removes a note. A name that is not there is no error.
	Delete(name string) error
}

// Remover takes away notes that have no file, and brings them back. Several goroutines may use it at once.
type Remover interface {
	// Remove deletes a note from Add and returns what it was. The error is fs.ErrNotExist if there
	// is none, and ErrHasFile if the note came from the folder: there, only its file can go.
	Remove(name string) (Note, error)
	// Restore stores a removed note again, under its old name. The error is fs.ErrExist if
	// the name is taken in the meantime.
	Restore(note Note) error
}

// ErrHasFile says that a note belongs to the folder.
var ErrHasFile = errors.New("the note is a file in the folder of notes")

// Note is one stored document. The text is without the title.
type Note struct{ Name, Title, Text string }

// Matches is what a store knows about the answer to a query. It says nothing about the order.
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
