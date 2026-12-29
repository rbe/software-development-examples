// Package core is the inside of Aimee: everything that it does with notes, and the rules for it.
// What stands outside asks it, or offers it a place for notes.
package core

import (
	"context"
	"errors"
	"fmt"
	"io/fs"
	"strings"
	"time"
	"unicode/utf8"

	"example.org/aimee/document"
)

// Aimee is the core with everything that it needs. Several goroutines may use it at once.
type Aimee struct {
	ways  Ways
	notes Notes
	clock func() time.Time

	vectors Vectors // nil if Aimee knows only words

	model Model // nil if Aimee answers no questions
	tally Tally
	limit int // questions on one day
}

// New puts the core together. The clock says which day it is when a note is added.
func New(ways Ways, notes Notes, clock func() time.Time) *Aimee {
	return &Aimee{ways: ways, notes: notes, clock: clock}
}

// WithVectors returns an Aimee that also knows which notes are related.
func (a *Aimee) WithVectors(vectors Vectors) *Aimee {
	more := *a
	more.vectors = vectors
	return &more
}

// WithModel returns an Aimee that also answers questions, up to limit of them on one day.
func (a *Aimee) WithModel(model Model, tally Tally, limit int) *Aimee {
	more := *a
	more.model, more.tally, more.limit = model, tally, limit
	return &more
}

// Has reports whether there is a way to search with this name.
func (a *Aimee) Has(way string) bool {
	_, known := a.ways[way]
	return known
}

// Related returns the notes that are most similar to this one, or none if Aimee knows only words.
func (a *Aimee) Related(owner Owner, name string) ([]Hit, error) {
	if a.vectors == nil {
		return nil, nil
	}
	near, err := a.vectors.Similar(owner, name, related)
	return hitsOf(near), err
}

// Refused says why Aimee does not take a note. The text is meant for the person who sent it.
type Refused string

func (r Refused) Error() string { return string(r) }

// Search answers the query of an owner in the way with this name. For a mistake in the query, the error is
// a *query.Error, and for an unknown way it is ErrUnknown.
func (a *Aimee) Search(ctx context.Context, owner Owner, by, text string) ([]Hit, error) {
	return a.ways.Find(ctx, owner, by, text)
}

// Get returns one note. The error is fs.ErrNotExist if there is none.
func (a *Aimee) Get(owner Owner, name string) (Note, error) { return a.notes.Get(owner, name) }

// Add stores a new note under today's date and its title, and returns its name.
// It never replaces a note. The error is Refused if the note breaks a rule.
func (a *Aimee) Add(owner Owner, title, text string) (string, error) {
	title, err := document.CleanTitle(title)
	if err != nil {
		return "", Refused(err.Error())
	}
	if !utf8.ValidString(text) {
		return "", Refused("the text is not in UTF-8")
	}
	first := document.FileName(a.clock().Format("2006-01-02"), title)
	name := first
	for number := 2; ; number++ {
		err := a.Restore(owner, Note{name, title, text})
		if !errors.Is(err, fs.ErrExist) {
			return name, err
		}
		name = fmt.Sprintf("%s-%d.txt", strings.TrimSuffix(first, ".txt"), number)
	}
}

// Remove deletes a note without a file and returns what it was. The errors are those of Remover.
func (a *Aimee) Remove(owner Owner, name string) (Note, error) {
	return a.notes.Remove(owner, name)
}

// Restore stores a note under the name that it has. The error is fs.ErrExist if the name is taken.
func (a *Aimee) Restore(owner Owner, note Note) error {
	d := document.Start(note.Name)
	d.Read(note.Title + "\n\n" + note.Text)
	return store(owner, d, a.notes.Insert)
}

// Take stores a document from the folder that has been read, in place of its older version.
// If it could not be read, the older version goes too, because the file no longer says that.
func (a *Aimee) Take(owner Owner, d *document.Document) error {
	if d.State() == document.Failed {
		return errors.Join(d.Problem(), a.Forget(owner, d.Name()))
	}
	return store(owner, d, a.notes.Put)
}

// Forget removes a note whose file is gone.
func (a *Aimee) Forget(owner Owner, name string) error { return a.notes.Delete(owner, name) }

// store leads a document from read to searchable, or to failed.
func store(owner Owner, d *document.Document, put func(Owner, *document.Document) error) error {
	if d.State() == document.Failed {
		return d.Problem()
	}
	d.Index()
	if err := put(owner, d); err != nil {
		d.Fail(err)
		return err
	}
	d.Stored()
	return nil
}
