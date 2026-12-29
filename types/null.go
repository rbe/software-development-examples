// The latest note of a list that may be empty. Stops with an error on purpose.
package main

import "fmt"

type Note struct {
	Title string
}

func latest(notes []Note) *Note {
	if len(notes) == 0 {
		return nil
	}
	return &notes[len(notes)-1]
}

func main() {
	notes := []Note{{Title: "Bins"}}
	fmt.Println(latest(notes).Title)
	fmt.Println(latest(notes[:0]).Title)
}
