package query

// Wanted returns the words of a query that a note should contain, without those after "not".
func Wanted(node Node) []string { return Visit(node, collector{}) }

type collector struct{}

var _ Visitor[[]string] = collector{}

func (collector) Word(n Word) []string   { return []string{n.Text} }
func (collector) Since(Since) []string   { return nil }
func (collector) Before(Before) []string { return nil }
func (collector) Not(Not) []string       { return nil }
func (c collector) And(n And) []string   { return append(Visit(n.Left, c), Visit(n.Right, c)...) }
func (c collector) Or(n Or) []string     { return append(Visit(n.Left, c), Visit(n.Right, c)...) }
