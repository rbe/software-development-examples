package importer

import (
	"strings"
	"testing"
)

func TestImport(t *testing.T) {
	for _, c := range []struct{ name, data, title string }{
		{"hedge.md", "# Hedge\n", "Hedge"},
		{"OLD.CSV", "\ufefftitle\nLadder\n", "Ladder"},
		{"club.ics", event("DTSTART:20260514", "SUMMARY:Book club"), "Book club"},
	} {
		notes, err := Import(c.name, []byte(c.data))
		if err != nil || len(notes) != 1 || notes[0].Title != c.title {
			t.Errorf("%s: got %+q, %v", c.name, notes, err)
		}
	}
}

func TestImportRefuses(t *testing.T) {
	for _, c := range []struct{ name, data, want string }{
		{"plan.doc", "x", `plan.doc: no importer for ".doc"`},
		{"half.pdf", "%PDF-1.7", "half.pdf: not a PDF file, or damaged"},
		{"empty.md", "\n", "empty.md: no title and no text"},
		{"noise.xyz", "\xe9", `noise.xyz: no importer for ".xyz"`},
		{"old.md", "Caf\xe9", "old.md: not UTF-8"},
		{"big.csv", strings.Repeat("a", largest+1), "big.csv: larger than 10 MiB"},
		{"list.csv", "title,date\nLadder,May\n", `list.csv: line 2: "May" is not a day like 2026-05-14`},
	} {
		notes, err := Import(c.name, []byte(c.data))
		if err == nil || err.Error() != c.want || notes != nil {
			t.Errorf("got %+q, %v, want %s", notes, err, c.want)
		}
	}
}
