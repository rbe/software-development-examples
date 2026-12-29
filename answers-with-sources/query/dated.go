package query

// Dated reports whether a query says when a note was written.
func Dated(node Node) bool { return Visit(node, dater{}) }

type dater struct{}

var _ Visitor[bool] = dater{}

func (dater) Word(Word) bool     { return false }
func (dater) Since(Since) bool   { return true }
func (dater) Before(Before) bool { return true }
func (dater) Not(Not) bool       { return false }
func (d dater) And(n And) bool   { return Visit(n.Left, d) || Visit(n.Right, d) }
func (d dater) Or(n Or) bool     { return Visit(n.Left, d) && Visit(n.Right, d) }
