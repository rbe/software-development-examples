// mupdf prints the text of a PDF file as github.com/gen2brain/go-fitz sees it.
package main

import (
	"fmt"
	"log"
	"os"

	"github.com/gen2brain/go-fitz"
)

func main() {
	file, err := fitz.New(os.Args[1])
	if err != nil {
		log.Fatal(err)
	}
	defer file.Close()
	for page := range file.NumPage() {
		text, err := file.Text(page)
		if err != nil {
			log.Fatal(err)
		}
		fmt.Println(text)
	}
}
