package query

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
func Match(node Node, note Note) bool { return Visit(node, matcher{note}) }

type matcher struct{ note Note }

var _ Visitor[bool] = matcher{} // the compiler checks that no kind of node is missing

func (m matcher) Word(n Word) bool     { return m.note.Words[n.Text] }
func (m matcher) Since(n Since) bool   { return m.note.Date != "" && m.note.Date >= n.Date }
func (m matcher) Before(n Before) bool { return m.note.Date != "" && m.note.Date < n.Date }
func (m matcher) Not(n Not) bool       { return !Visit(n.Inner, m) }
func (m matcher) And(n And) bool       { return Visit(n.Left, m) && Visit(n.Right, m) }
func (m matcher) Or(n Or) bool         { return Visit(n.Left, m) || Visit(n.Right, m) }
