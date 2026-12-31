package query

import "fmt"

// Note is what a query looks at: the words of a note, and its date or "".
type Note struct {
	Date  string
	Words map[string]bool
}

// NewNote splits the text into its words. The date looks like 2026-05-14.
func NewNote(date, text string) Note {
	words := map[string]bool{}
	for _, word := range Split(text) {
		words[word] = true
	}
	return Note{date, words}
}

// Match evaluates the tree for one note.
func Match(node Node, note Note) bool {
	switch n := node.(type) {
	case Word:
		return note.Words[n.Text]
	case Since:
		return note.Date != "" && note.Date >= n.Date
	case Before:
		return note.Date != "" && note.Date < n.Date
	case Not:
		return !Match(n.Inner, note)
	case And:
		return Match(n.Left, note) && Match(n.Right, note)
	case Or:
		return Match(n.Left, note) || Match(n.Right, note)
	}
	panic(fmt.Sprintf("no rule for a node of type %T", node))
}
