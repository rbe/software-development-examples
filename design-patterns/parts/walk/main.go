// walk looks for the first note about a terrace, and says which files it had to open.
package main

import (
	"fmt"
	"iter"
	"log"
	"maps"
	"os"
	"path/filepath"
	"slices"
	"strings"

	"example.org/aimee/document"
	"example.org/aimee/watch"
)

// documents reads the files of a folder one by one, each only when the loop asks for it.
func documents(folder string, names []string) iter.Seq[*document.Document] {
	return func(yield func(*document.Document) bool) {
		for _, name := range names {
			d := document.Start(name)
			fmt.Println("opened:", name)
			if content, err := os.ReadFile(filepath.Join(folder, name)); err != nil {
				d.Fail(err)
			} else {
				d.Read(string(content))
			}
			if !yield(d) {
				return // the loop has seen enough
			}
		}
	}
}

func main() {
	state, err := watch.Look("collection")
	if err != nil {
		log.Fatal(err)
	}
	names := slices.Sorted(maps.Keys(state))
	for d := range documents("collection", names) {
		if d.State() == document.Read && strings.Contains(d.Text(), "terrace") {
			fmt.Printf("found: %s, %d files in the folder\n", d.Title(), len(names))
			break
		}
	}
}
