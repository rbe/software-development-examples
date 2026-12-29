package query

// ToSQL turns a tree into a condition on the table documents, and the values
// for its placeholders. No text from the query stands in the condition itself.
func ToSQL(node Node) (string, []any) {
	c := Visit(node, translator{})
	return c.text, c.values
}

type condition struct {
	text   string
	values []any
}

type translator struct{}

var _ Visitor[condition] = translator{}

func (translator) Word(n Word) condition {
	return condition{"id IN (SELECT document_id FROM words WHERE word = ?)", []any{n.Text}}
}

func (translator) Since(n Since) condition {
	return condition{"(date IS NOT NULL AND date >= ?)", []any{n.Date}}
}

func (translator) Before(n Before) condition {
	return condition{"(date IS NOT NULL AND date < ?)", []any{n.Date}}
}

func (t translator) Not(n Not) condition {
	inner := Visit(n.Inner, t)
	return condition{"NOT " + inner.text, inner.values}
}

func (t translator) And(n And) condition { return t.both(n.Left, "AND", n.Right) }
func (t translator) Or(n Or) condition   { return t.both(n.Left, "OR", n.Right) }

func (t translator) both(left Node, operator string, right Node) condition {
	first, second := Visit(left, t), Visit(right, t)
	return condition{"(" + first.text + " " + operator + " " + second.text + ")", append(first.values, second.values...)}
}
