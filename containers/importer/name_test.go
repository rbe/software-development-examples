package importer

import (
	"strings"
	"testing"
)

func TestFileName(t *testing.T) {
	for _, c := range []struct{ date, title, want string }{
		{"2026-05-14", "Book club", "2026-05-14-book-club.txt"},
		{"", "Ladder", "ladder.txt"},
		{"", "Café: the roof!", "café-the-roof.txt"},
		{"", "../../secret", "secret.txt"},
		{"", `C:\new`, "c-new.txt"},
		{"", "?!", "note.txt"},
		{"", strings.Repeat("é", 80), strings.Repeat("é", 60) + ".txt"},
		{"", strings.Repeat("a", 59) + " b", strings.Repeat("a", 59) + ".txt"},
	} {
		if got := FileName(Note{Date: c.date, Title: c.title}); got != c.want {
			t.Errorf("%+q: got %+q, want %+q", c.title, got, c.want)
		}
	}
}
