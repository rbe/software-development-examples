// tabula prints the text of a PDF file as github.com/tsawler/tabula sees it.
package main

import (
	"fmt"
	"log"
	"os"

	"github.com/tsawler/tabula"
)

func main() {
	text, warnings, err := tabula.Open(os.Args[1]).Text()
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println(text)
	for _, w := range warnings {
		fmt.Fprintln(os.Stderr, "Warning:", w.Message)
	}
}
