// aimee-query prints the names of the notes that match a query.
package main

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"time"
	"unicode/utf8"

	"example.org/aimee/query"
)

func main() {
	if len(os.Args) < 3 {
		fail("Usage: aimee-query FOLDER QUERY, or aimee-query --tree QUERY")
	}
	text := strings.Join(os.Args[2:], " ")
	node, err := query.Parse(text)
	var mistake *query.Error
	if errors.As(err, &mistake) {
		fail(mistake.Explain(text))
	}
	if os.Args[1] == "--tree" {
		fmt.Println(node)
		return
	}
	if err := search(os.Args[1], node); err != nil {
		fail(err.Error())
	}
}

func fail(message string) {
	fmt.Fprintln(os.Stderr, message)
	os.Exit(1)
}

func search(folder string, node query.Node) error {
	files, err := os.ReadDir(folder)
	if err != nil {
		return err
	}
	for _, file := range files {
		name := file.Name()
		if ext := filepath.Ext(name); ext != ".txt" && ext != ".md" {
			continue
		}
		data, err := os.ReadFile(filepath.Join(folder, name))
		if err != nil || !utf8.Valid(data) {
			fmt.Fprintln(os.Stderr, "Skipped:", name)
			continue
		}
		if query.Match(node, query.NewNote(dateOf(name), string(data))) {
			fmt.Println(name)
		}
	}
	return nil
}

// dateOf returns the date at the start of a file name, or "".
func dateOf(name string) string {
	if len(name) < 10 {
		return ""
	}
	if _, err := time.Parse("2006-01-02", name[:10]); err != nil {
		return ""
	}
	return name[:10]
}
