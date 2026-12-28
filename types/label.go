// Two types share a behavior through an interface that neither of them names.
package main

import "fmt"

type Labeler interface {
	Label() string
}

type Note struct {
	Title, Date string
}

func (n Note) Label() string {
	return n.Title + " (" + n.Date + ")"
}

type Document struct {
	Title string
}

func (d Document) Label() string {
	return d.Title
}

func printLabel(item Labeler) {
	fmt.Println("[", item.Label(), "]")
}

func main() {
	printLabel(Note{"Bins", "2026-08-30"})
	printLabel(Document{"Lease"})
}
