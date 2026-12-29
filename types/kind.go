// An enumeration in Go is a row of numbered constants.
package main

import "fmt"

type Kind int

const (
	Note Kind = iota
	Document
)

func main() {
	var kind Kind = 7
	fmt.Println(Note, Document, kind)
}
