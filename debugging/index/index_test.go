package index

import (
	"slices"
	"testing"

	"example.org/practice/query"
)

func TestSearch(t *testing.T) {
	x := New()
	x.Put("2026-01-25-winter.txt", "The terrace in winter")
	x.Put("2026-05-23-boards.txt", "New boards for the terrace")
	x.Put("plants.md", "Plants for the garden")
	for text, want := range map[string][]string{
		"terrace":            {"2026-01-25-winter.txt", "2026-05-23-boards.txt"},
		"terrace winter":     {"2026-01-25-winter.txt"},
		"terrace not winter": {"2026-05-23-boards.txt"},
		"garden or winter":   {"2026-01-25-winter.txt", "plants.md"},
		"snow":               nil,
	} {
		node, err := query.Parse(text)
		if err != nil {
			t.Fatal(err)
		}
		if got := x.Search(node); !slices.Equal(got, want) {
			t.Errorf("%s: got %v, want %v", text, got, want)
		}
	}
}
