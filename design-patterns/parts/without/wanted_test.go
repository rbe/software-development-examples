package without

import (
	"slices"
	"testing"

	"example.org/aimee/query"
)

func TestSameWordsAsTheVisitor(t *testing.T) {
	for _, text := range []string{"ladder", "ladder not cellar", "(a or b) since:2026-05 not (c d)", "not not a"} {
		node, err := query.Parse(text)
		if err != nil {
			t.Fatal(err)
		}
		if got, want := Wanted(node), query.Wanted(node); !slices.Equal(got, want) {
			t.Errorf("%s: got %v, want %v", text, got, want)
		}
	}
}
