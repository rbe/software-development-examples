// The small search in Go: a loop, a struct with a method, and nothing hidden.
package main

import (
	"cmp"
	"fmt"
	"log"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"unicode"
)

type Entry struct {
	name  string
	words []string
}

func (e Entry) count(wanted []string) int {
	total := 0
	for _, word := range wanted {
		if !slices.Contains(e.words, word) {
			return 0
		}
		for _, found := range e.words {
			if found == word {
				total++
			}
		}
	}
	return total
}

func split(text string) []string {
	var words []string
	for _, part := range strings.Fields(strings.ToLower(text)) {
		word := strings.TrimFunc(part, func(char rune) bool {
			return !unicode.IsLetter(char) && !unicode.IsDigit(char)
		})
		if word != "" {
			words = append(words, word)
		}
	}
	return words
}

type hit struct {
	count int
	name  string
}

func search(entries []Entry, wanted []string) []hit {
	var hits []hit
	for _, entry := range entries {
		if count := entry.count(wanted); count > 0 {
			hits = append(hits, hit{count, entry.name})
		}
	}
	slices.SortFunc(hits, func(a, b hit) int {
		return cmp.Or(cmp.Compare(b.count, a.count), cmp.Compare(a.name, b.name))
	})
	return hits
}

func main() {
	paths, err := filepath.Glob("collection/*-*")
	if err != nil {
		log.Fatal(err)
	}
	var entries []Entry
	for _, path := range paths {
		text, err := os.ReadFile(path)
		if err != nil {
			log.Fatal(err)
		}
		entries = append(entries, Entry{filepath.Base(path), split(string(text))})
	}
	for _, hit := range search(entries, split(strings.Join(os.Args[1:], " "))) {
		fmt.Println(hit.count, hit.name)
	}
}
