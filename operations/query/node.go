// Package query understands the search language of Aimee.
package query

import "fmt"

// Node is one node of the syntax tree. String prints the tree below it.
type Node interface {
	String() string
}

// Word matches a note that contains this word.
type Word struct{ Text string }

// Since matches a note from this month or day, or later.
type Since struct{ Date string }

// Before matches a note from before this month or day.
type Before struct{ Date string }

// Not matches what the node below it does not match.
type Not struct{ Inner Node }

// And matches what both sides match.
type And struct{ Left, Right Node }

// Or matches what at least one side matches.
type Or struct{ Left, Right Node }

func (n Word) String() string   { return n.Text }
func (n Since) String() string  { return "since:" + n.Date }
func (n Before) String() string { return "before:" + n.Date }
func (n Not) String() string    { return fmt.Sprintf("(not %s)", n.Inner) }
func (n And) String() string    { return fmt.Sprintf("(%s and %s)", n.Left, n.Right) }

func (n Or) String() string { return fmt.Sprintf("(%s or %s)", n.Left, n.Right) }
