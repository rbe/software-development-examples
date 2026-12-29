package query

import (
	"strings"
	"time"
	"unicode"
)

// Split returns the words of a text, normalized like those of text.py.
func Split(text string) []string {
	var words []string
	for _, part := range strings.Fields(normalize(text)) {
		if word := trim(part); word != "" {
			words = append(words, word)
		}
	}
	return words
}

func normalize(text string) string {
	return strings.ReplaceAll(strings.ToLower(text), "ß", "ss")
}

// trim cuts both ends until a letter or a digit comes.
func trim(part string) string {
	part = strings.TrimLeftFunc(part, func(c rune) bool {
		return !unicode.IsLetter(c) && !unicode.IsNumber(c)
	})
	return strings.TrimRightFunc(part, func(c rune) bool {
		return !unicode.IsLetter(c) && !unicode.IsNumber(c) && !unicode.IsMark(c)
	})
}

func separates(c rune) bool {
	return strings.ContainsRune("() \t\n\r", c)
}

// isName reports whether the text consists of letters only.
func isName(text string) bool {
	for _, c := range text {
		if !unicode.IsLetter(c) {
			return false
		}
	}
	return text != ""
}

// isDate accepts a month or a day, 2026-05 or 2026-05-14.
func isDate(text string) bool {
	_, month := time.Parse("2006-01", text)
	_, day := time.Parse("2006-01-02", text)
	return month == nil || day == nil
}

// Wanted returns the words of a query that a note should contain, without those after "not".
func Wanted(node Node) []string {
	switch n := node.(type) {
	case Word:
		return []string{n.Text}
	case And:
		return append(Wanted(n.Left), Wanted(n.Right)...)
	case Or:
		return append(Wanted(n.Left), Wanted(n.Right)...)
	}
	return nil
}
