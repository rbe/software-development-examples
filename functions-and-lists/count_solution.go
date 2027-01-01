// One solution of the exercise, part D: count the words of all notes in Go.
package main

import (
	"fmt"
	"strings"
)

func cleanWord(word string) string {
	return strings.ToLower(strings.Trim(word, ".,:;!?"))
}

func countWords(notes []string) map[string]int {
	counts := map[string]int{}
	for _, note := range notes {
		for _, part := range strings.Fields(note) {
			word := cleanWord(part)
			if word != "" {
				counts[word]++
			}
		}
	}
	return counts
}

func main() {
	notes := []string{"Buy milk and tea.", "Tea is in the red tin."}
	fmt.Println(countWords(notes))
}
