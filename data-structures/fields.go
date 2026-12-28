package main

import "fmt"

type Note struct {
	Name  string
	Title string
	Words int
}

func main() {
	note := Note{Name: "2026-08-30-bins.txt", Title: "Bins", Words: 10}
	fmt.Println(note.Title, note.Words)
}
