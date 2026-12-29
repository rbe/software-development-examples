package index

import (
	"slices"
	"testing"

	"example.org/practice/query"
)

func TestChangedNoteIsFound(t *testing.T) {
	x := New()
	x.Put("2026-06-11-roof-cafe.txt", "a terrace with a view")
	x.Put("2026-01-25-winter-terrace.txt", "the terrace in winter")
	node, _ := query.Parse("terrace winter")
	want := []string{"2026-01-25-winter-terrace.txt"}
	if got := x.Search(node); !slices.Equal(got, want) {
		t.Errorf("got %v, want %v", got, want)
	}
}

func TestOrInBothDirections(t *testing.T) {
	x := New()
	x.Put("2026-01-25-winter-terrace.txt", "winter")
	x.Put("2026-03-09-passport.txt", "passport")
	winter, passport := query.Word{Text: "winter"}, query.Word{Text: "passport"}
	for _, node := range []query.Node{query.Or{Left: winter, Right: passport}, query.Or{Left: passport, Right: winter}} {
		if got := x.Search(node); len(got) != 2 {
			t.Errorf("%s: got %v, want both notes", node, got)
		}
	}
}
