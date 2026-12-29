// Package document follows one version of a note on its way from a name to something that a search finds.
package document

import (
	"errors"
	"fmt"
	"slices"
	"strings"
	"unicode/utf8"

	"example.org/aimee/query"
)

// State says how far a document has come.
type State string

const (
	New        State = "new"        // only its name is known
	Read       State = "read"       // its text is here
	Indexed    State = "indexed"    // its words are counted
	Searchable State = "searchable" // it is stored, and searches find it
	Failed     State = "failed"     // it goes no further, and Problem says why
)

// next holds every allowed step. Searchable and Failed are ends:
// a changed file is a new Document.
var next = map[State][]State{
	New:     {Read, Failed},
	Read:    {Indexed, Failed},
	Indexed: {Searchable, Failed},
}

// Document is one version of a note. Only the methods below change it.
//
// Always true: it has a Problem exactly if it has failed,
// and Counts only from Indexed on.
type Document struct {
	name        string
	state       State
	title, text string
	counts      map[string]int
	problem     error
}

// Start returns a new document. Of the note, only the name is known.
func Start(name string) *Document { return &Document{name: name, state: New} }

func (d *Document) Name() string           { return d.name }
func (d *Document) State() State           { return d.state }
func (d *Document) Title() string          { return d.title }
func (d *Document) Text() string           { return d.text } // without the title
func (d *Document) Counts() map[string]int { return d.counts }
func (d *Document) Problem() error         { return d.problem }

// moveTo is the only place that changes the state. A forbidden step is a mistake in the program.
func (d *Document) moveTo(state State) {
	if !slices.Contains(next[d.state], state) {
		panic(fmt.Sprintf("document %s: no way from %s to %s", d.name, d.state, state))
	}
	d.state = state
}

// Read takes in the content of the file: the title is the first line. The document must be new.
// Afterwards it is read, or it has failed because the content is not in UTF-8.
func (d *Document) Read(content string) {
	if !utf8.ValidString(content) {
		d.Fail(errors.New(d.name + " is not in UTF-8"))
		return
	}
	d.moveTo(Read)
	title, text, _ := strings.Cut(strings.TrimSpace(content), "\n")
	d.title, d.text = strings.TrimSpace(title), strings.TrimSpace(text)
}

// Index counts the words of title and text. The document must be read.
func (d *Document) Index() {
	d.moveTo(Indexed)
	d.counts = map[string]int{}
	for _, word := range query.Split(d.title + "\n" + d.text) {
		d.counts[word]++
	}
}

// Stored notes that searches find the document now. It must be indexed.
func (d *Document) Stored() { d.moveTo(Searchable) }

// Fail ends the way of a document that is not searchable yet. It needs a reason.
func (d *Document) Fail(reason error) {
	if reason == nil {
		panic("document " + d.name + ": failed without a reason")
	}
	d.moveTo(Failed)
	d.problem = reason
}
