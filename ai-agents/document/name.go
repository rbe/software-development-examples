package document

import (
	"fmt"
	"strings"
	"unicode"
	"unicode/utf8"
)

const (
	maxTitle = 200 // characters
	maxName  = 60  // characters of a title that get into the file name
)

// CleanTitle checks a title that comes from outside and returns it in one line, without extra spaces.
func CleanTitle(title string) (string, error) {
	title = strings.Join(strings.Fields(title), " ")
	if n := utf8.RuneCountInString(title); n == 0 || n > maxTitle || !utf8.ValidString(title) {
		return "", fmt.Errorf("a note needs a title of up to %d characters", maxTitle)
	}
	return title, nil
}

// FileName makes a file name such as 2026-05-14-book-club.txt. The date may be empty.
// Only letters and digits get into it, so that no title leads to another folder.
func FileName(date, title string) string {
	words := strings.FieldsFunc(strings.ToLower(title), func(c rune) bool {
		return !unicode.IsLetter(c) && !unicode.IsDigit(c)
	})
	name := []rune(strings.Join(words, "-"))
	short := strings.TrimRight(string(name[:min(len(name), maxName)]), "-")
	if short == "" {
		short = "note"
	}
	if date != "" {
		short = date + "-" + short
	}
	return short + ".txt"
}
