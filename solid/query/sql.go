package query

import "fmt"

// ToSQL turns a tree into a condition on the table documents, and the values
// for its placeholders. No text from the query stands in the condition itself.
func ToSQL(node Node) (string, []any) {
	switch n := node.(type) {
	case Word:
		return "id IN (SELECT document_id FROM words WHERE word = ?)", []any{n.Text}
	case Since:
		return "(date IS NOT NULL AND date >= ?)", []any{n.Date}
	case Before:
		return "(date IS NOT NULL AND date < ?)", []any{n.Date}
	case Not:
		inner, values := ToSQL(n.Inner)
		return "NOT " + inner, values
	case And:
		return both(n.Left, "AND", n.Right)
	case Or:
		return both(n.Left, "OR", n.Right)
	}
	panic(fmt.Sprintf("no rule for a node of type %T", node))
}

func both(left Node, operator string, right Node) (string, []any) {
	first, values := ToSQL(left)
	second, more := ToSQL(right)
	return "(" + first + " " + operator + " " + second + ")", append(values, more...)
}
