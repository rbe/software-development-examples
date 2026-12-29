package query

import "fmt"

// Visitor answers one question about a tree. It has a method for each kind of node.
type Visitor[T any] interface {
	Word(Word) T
	Since(Since) T
	Before(Before) T
	Not(Not) T
	And(And) T
	Or(Or) T
}

// Visit calls the method that fits the node. For the nodes below, the visitor calls Visit itself.
func Visit[T any](node Node, v Visitor[T]) T {
	switch n := node.(type) {
	case Word:
		return v.Word(n)
	case Since:
		return v.Since(n)
	case Before:
		return v.Before(n)
	case Not:
		return v.Not(n)
	case And:
		return v.And(n)
	case Or:
		return v.Or(n)
	}
	panic(fmt.Sprintf("no rule for a node of type %T", node))
}
