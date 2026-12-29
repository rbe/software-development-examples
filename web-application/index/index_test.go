package index

import (
	"fmt"
	"slices"
	"sync"
	"testing"

	"example.org/aimee/query"
)

func search(t *testing.T, x *Index, text string) []string {
	t.Helper()
	node, err := query.Parse(text)
	if err != nil {
		t.Fatal(err)
	}
	return x.Search(node)
}

func TestSearch(t *testing.T) {
	x := New()
	x.Put("2026-01-25-winter.txt", "The terrace in winter")
	x.Put("2026-05-23-boards.txt", "New boards for the terrace")
	x.Put("plants.md", "Plants for the garden")
	for text, want := range map[string][]string{
		"terrace":                     {"2026-01-25-winter.txt", "2026-05-23-boards.txt"},
		"terrace not winter":          {"2026-05-23-boards.txt"},
		"winter or garden":            {"2026-01-25-winter.txt", "plants.md"},
		"(winter or garden) terrace":  {"2026-01-25-winter.txt"},
		"the since:2026-05":           {"2026-05-23-boards.txt"},
		"not terrace":                 {"plants.md"},
		"snow":                        nil,
		"not (terrace or for or the)": nil,
	} {
		if got := search(t, x, text); !slices.Equal(got, want) {
			t.Errorf("%s: got %v, want %v", text, got, want)
		}
	}
}

func TestReplaceAndDelete(t *testing.T) {
	x := New()
	x.Put("a.txt", "old words")
	x.Put("a.txt", "new words")
	if got := search(t, x, "old"); len(got) != 0 {
		t.Errorf("the old text is still found: %v", got)
	}
	x.Delete("a.txt")
	x.Delete("a.txt")
	if x.Len() != 0 || len(x.names) != 0 {
		t.Errorf("after Delete: %d notes, %d words", x.Len(), len(x.names))
	}
}

func TestManyAtOnce(t *testing.T) {
	x := New()
	var workers sync.WaitGroup
	for worker := range 4 {
		workers.Go(func() {
			for i := range 500 {
				x.Put(fmt.Sprintf("%d-%d.txt", worker, i), "terrace")
				x.Search(query.Word{Text: "terrace"})
			}
		})
	}
	workers.Wait()
	if got := len(search(t, x, "terrace")); got != 2000 {
		t.Errorf("found %d of 2000 notes", got)
	}
}
