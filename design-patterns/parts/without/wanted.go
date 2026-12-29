// Package without holds the words of a query without a visitor, as they were before this chapter.
package without

import "example.org/aimee/query"

// Wanted returns the words of a query that a note should contain, without those after "not".
func Wanted(node query.Node) []string {
	switch n := node.(type) {
	case query.Word:
		return []string{n.Text}
	case query.And:
		return append(Wanted(n.Left), Wanted(n.Right)...)
	case query.Or:
		return append(Wanted(n.Left), Wanted(n.Right)...)
	}
	return nil
}
