package core

import (
	"context"
	"errors"
	"slices"
	"testing"
)

func fixed(names ...string) Way {
	var hits []Hit
	for _, name := range names {
		hits = append(hits, Hit{Source: name})
	}
	return func(context.Context, Owner, string) ([]Hit, error) { return hits, nil }
}

func sources(hits []Hit) []string {
	var names []string
	for _, hit := range hits {
		names = append(names, hit.Source)
	}
	return names
}

func TestBoth(t *testing.T) {
	for _, c := range []struct {
		what          string
		first, second Way
		want          []string
	}{
		{"found twice comes first", fixed("a", "b"), fixed("c", "b"), []string{"b", "a", "c"}},
		{"one finds nothing", fixed(), fixed("b", "a"), []string{"b", "a"}},
		{"only five of each count", fixed("a", "b", "c", "d", "e", "x"), fixed("x"), []string{"a", "x", "b", "c", "d", "e"}},
	} {
		hits, err := Both(c.first, c.second)(t.Context(), noor, "a question")
		if got := sources(hits); err != nil || !slices.Equal(got, c.want) {
			t.Errorf("%s: got %v, %v, want %v", c.what, got, err, c.want)
		}
	}
}

// Half an answer would look like a whole one.
func TestBothNeedsBoth(t *testing.T) {
	down := func(context.Context, Owner, string) ([]Hit, error) { return nil, ErrNoMeaning }
	if hits, err := Both(fixed("a"), down)(t.Context(), noor, "a question"); hits != nil || !errors.Is(err, ErrNoMeaning) {
		t.Errorf("got %v, %v", hits, err)
	}
}

func TestAnyWord(t *testing.T) {
	way := AnyWord(fake{Documents: 4, With: map[string]int{"the": 4, "ladder": 1}, Found: []Match{
		match("a.txt", "", map[string]float64{"the": 0.5}),
		match("b.txt", "", map[string]float64{"the": 0.1, "ladder": 0.1}),
	}})
	hits, err := way(t.Context(), noor, "the ladder")
	if got := sources(hits); err != nil || !slices.Equal(got, []string{"b.txt"}) {
		t.Errorf("a word that is everywhere counts: %v, %v", got, err)
	}
	if hits, err := way(t.Context(), noor, "?"); hits != nil || err != nil {
		t.Errorf("no word: %v, %v", hits, err)
	}
}
