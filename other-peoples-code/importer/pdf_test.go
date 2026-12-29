package importer

import (
	"os"
	"strings"
	"testing"
)

func TestPDF(t *testing.T) {
	data, err := os.ReadFile("../samples/minutes.pdf")
	if err != nil {
		t.Fatal(err)
	}
	notes, err := Import("Minutes.PDF", data)
	if err != nil || len(notes) != 1 {
		t.Fatalf("got %d notes, %v", len(notes), err)
	}
	note := notes[0]
	if note.Title != "Minutes of the autumn meeting" || !strings.HasPrefix(note.Text, "Hilltop Observatory Club") {
		t.Errorf("got %q, %q", note.Title, note.Text)
	}
}
