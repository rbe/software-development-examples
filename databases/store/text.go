package store

import (
	"slices"
	"strings"
	"unicode"

	"example.org/aimee/query"
)

// plain keeps only letters and digits, so that no title leads to another folder.
func plain(title string) string {
	words := strings.FieldsFunc(strings.ToLower(title), func(c rune) bool {
		return !unicode.IsLetter(c) && !unicode.IsDigit(c)
	})
	name := []rune(strings.Join(words, "-"))
	short := strings.Trim(string(name[:min(len(name), 50)]), "-")
	if short == "" {
		return "note"
	}
	return short
}

// parts separates the title, which is the first line, from the rest.
func parts(text string) (title, body string) {
	title, body, _ = strings.Cut(strings.TrimSpace(text), "\n")
	return strings.TrimSpace(title), strings.TrimSpace(body)
}

// excerpt returns the first line with one of the words, or else the first line.
func excerpt(body string, words []string) string {
	lines := strings.Split(body, "\n")
	best := lines[0]
	for _, line := range lines {
		if slices.ContainsFunc(query.Split(line), func(word string) bool { return slices.Contains(words, word) }) {
			best = line
			break
		}
	}
	letters := []rune(strings.TrimSpace(best))
	if len(letters) > 200 {
		return string(letters[:200]) + "…"
	}
	return string(letters)
}
