// Prints the title of a note, cut off after 20 bytes.
package main

import (
	"fmt"
	"os"
)

type Note struct {
	Title string
}

func show(note Note) {
	if len(note.Title) > 20 {
		fmt.Println(note.Title[:20] + "...")
	} else {
		fmt.Println(note.Title)
	}
}

func main() {
	show(Note{Title: os.Args[1]})
}
