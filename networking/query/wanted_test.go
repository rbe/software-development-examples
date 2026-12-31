package query

import (
	"slices"
	"testing"
)

func TestWanted(t *testing.T) {
	for text, want := range map[string][]string{
		"beer":                             {"beer"},
		"terrace and not winter":           {"terrace"},
		"terrace or garden":                {"terrace", "garden"},
		"(river or garden) since:2026-05":  {"river", "garden"},
		"beer not (winter or (snow rain))": {"beer"},
		"since:2026-05":                    nil,
	} {
		node, err := Parse(text)
		if err != nil {
			t.Fatal(err)
		}
		if got := Wanted(node); !slices.Equal(got, want) {
			t.Errorf("%s: got %q, want %q", text, got, want)
		}
	}
}
