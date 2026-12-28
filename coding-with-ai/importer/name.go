package importer

import (
	"strings"
	"unicode"
)

// FileName makes a file name from a note, such as 2026-05-14-book-club.txt.
// Only letters and digits get into it, so that no title leads to another folder.
func FileName(note Note) string {
	words := strings.FieldsFunc(strings.ToLower(note.Title), func(c rune) bool {
		return !unicode.IsLetter(c) && !unicode.IsDigit(c)
	})
	name := []rune(strings.Join(words, "-"))
	if len(name) > 60 {
		name = name[:60]
	}
	short := strings.TrimRight(string(name), "-")
	if short == "" {
		short = "note"
	}
	if note.Date != "" {
		short = note.Date + "-" + short
	}
	return short + ".txt"
}
