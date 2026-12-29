// formats finds the titles of files. Each kind of file writes its title in another way.
package main

import (
	"fmt"
	"path/filepath"
	"strings"
)

// titleOf has to change for every new kind of file.
func titleOf(name, text string) string {
	first, _, _ := strings.Cut(text, "\n")
	switch filepath.Ext(name) {
	case ".md":
		return strings.TrimLeft(first, "# ")
	case ".csv":
		return strings.Split(first, ",")[0]
	}
	return first
}

// A format knows one kind of file.
type format func(first string) string

func markdown(first string) string { return strings.TrimLeft(first, "# ") }
func csv(first string) string      { return strings.Split(first, ",")[0] }

// title does not change for a new kind of file. The map does.
func title(formats map[string]format, name, text string) string {
	first, _, _ := strings.Cut(text, "\n")
	if read, known := formats[filepath.Ext(name)]; known {
		return read(first)
	}
	return first
}

func main() {
	formats := map[string]format{".md": markdown, ".csv": csv}
	formats[".mail"] = func(first string) string { return strings.TrimPrefix(first, "Subject: ") }
	files := [][2]string{{"beds.md", "# Raised beds\n..."}, {"ferry.mail", "Subject: Ferry times\n..."}}
	for _, file := range files {
		fmt.Printf("%-12s%-22s%s\n", file[0], titleOf(file[0], file[1]), title(formats, file[0], file[1]))
	}
}
