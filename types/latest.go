// go run latest.go: the second result says whether there is a note.
package main

import "fmt"

type Note struct {
	Title string
}

func latest(notes []Note) (Note, bool) {
	if len(notes) == 0 {
		return Note{}, false
	}
	return notes[len(notes)-1], true
}

func main() {
	if note, ok := latest(nil); ok {
		fmt.Println(note.Title)
	} else {
		fmt.Println("no note yet")
	}
}
