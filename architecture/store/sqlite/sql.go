package sqlite

import "example.org/aimee/query"

// toSQL turns a tree into a condition on the table documents, and the values
// for its placeholders. No text from the query stands in the condition itself.
func toSQL(node query.Node) (string, []any) {
	c := query.Visit(node, translator{})
	return c.text, c.values
}

type condition struct {
	text   string
	values []any
}

type translator struct{}

var _ query.Visitor[condition] = translator{}

func (translator) Word(n query.Word) condition {
	return condition{"id IN (SELECT document_id FROM words WHERE word = ?)", []any{n.Text}}
}

func (translator) Since(n query.Since) condition {
	return condition{"(date IS NOT NULL AND date >= ?)", []any{n.Date}}
}

func (translator) Before(n query.Before) condition {
	return condition{"(date IS NOT NULL AND date < ?)", []any{n.Date}}
}

func (t translator) Not(n query.Not) condition {
	inner := query.Visit(n.Inner, t)
	return condition{"NOT " + inner.text, inner.values}
}

func (t translator) And(n query.And) condition { return t.both(n.Left, "AND", n.Right) }
func (t translator) Or(n query.Or) condition   { return t.both(n.Left, "OR", n.Right) }

func (t translator) both(left query.Node, operator string, right query.Node) condition {
	first, second := query.Visit(left, t), query.Visit(right, t)
	return condition{"(" + first.text + " " + operator + " " + second.text + ")", append(first.values, second.values...)}
}
