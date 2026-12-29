package core

import (
	"errors"

	"example.org/aimee/document"
	"example.org/aimee/query"
)

// Owner is the number of the person to whom a note belongs. Every question and every change names one.
// The zero value is nobody: it finds nothing.
type Owner int64

// Reader finds and shows the notes of one owner. What others have must not show, neither in a
// result nor in a number. Several goroutines may use it at once.
type Reader interface {
	// Matches returns the documents that match the query, in no particular order.
	Matches(owner Owner, node query.Node) (Matches, error)
	// Get returns one note. The error is fs.ErrNotExist if this owner has none with the name,
	// also when somebody else has one.
	Get(owner Owner, name string) (Note, error)
}

// Writer changes what a Reader finds. It gets only indexed documents, and afterwards
// searches find them. Several goroutines may use it at once.
type Writer interface {
	// Put stores a document from the folder, or replaces its older version.
	// The error is fs.ErrExist if the name belongs to a note without a file
	// and with another content.
	Put(owner Owner, d *document.Document) error
	// Insert stores a document that has no file.
	// The error is fs.ErrExist if the name is taken.
	Insert(owner Owner, d *document.Document) error
	// Delete removes a note. A name that is not there is no error.
	Delete(owner Owner, name string) error
}

// Remover takes away notes that have no file. Several goroutines may use it at once.
type Remover interface {
	// Remove deletes a note from Insert and returns what it was. The error is fs.ErrNotExist if there
	// is none, and ErrHasFile if the note came from the folder: there, only its file can go.
	Remove(owner Owner, name string) (Note, error)
}

// Notes is a complete place for notes.
type Notes interface {
	Reader
	Writer
	Remover
}

// ErrHasFile says that a note belongs to the folder.
var ErrHasFile = errors.New("the note is a file in the folder of notes")

// Note is one stored document. The text is without the title.
type Note struct{ Name, Title, Text string }

// Matches is what a place for notes knows about the answer to a query. It says nothing about the order.
type Matches struct {
	Found     []Match
	Documents int            // the number of all documents of this owner
	With      map[string]int // for each wanted word, the number of them with it
}

// Match is one document that matches.
type Match struct {
	Note
	Shares map[string]float64 // for each wanted word, its share of the document's words
}
