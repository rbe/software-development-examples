package search

import (
	"errors"
	"fmt"
	"math"
	"slices"
	"strings"
	"testing"

	"example.org/aimee/query"
	"example.org/aimee/store"
)

// fake finds the same documents for every query. It needs no database.
type fake store.Matches

func (f fake) Matches(query.Node) (store.Matches, error) { return store.Matches(f), nil }

func match(name, text string, shares map[string]float64) store.Match {
	return store.Match{Note: store.Note{Name: name, Title: name, Text: text}, Shares: shares}
}

func TestOrder(t *testing.T) {
	hits, err := Find(fake{Documents: 8, With: map[string]int{"old": 1, "ladder": 4}, Found: []store.Match{
		match("d.txt", "", map[string]float64{"ladder": 0.5}),
		match("c.txt", "", map[string]float64{"ladder": 0.5}),
		match("b.txt", "", map[string]float64{"ladder": 0.25, "old": 0.25}),
	}}, "ladder or old")
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, hit := range hits {
		names = append(names, hit.Source)
	}
	// "old" is rarer than "ladder". Equal scores go by name.
	if want := []string{"b.txt", "c.txt", "d.txt"}; !slices.Equal(names, want) {
		t.Errorf("got %v, want %v", names, want)
	}
	if want := 0.25*math.Log(2) + 0.25*math.Log(8); math.Abs(hits[0].Score-want) > 1e-9 {
		t.Errorf("score %v, want %v", hits[0].Score, want)
	}
}

func TestAtMostAHundred(t *testing.T) {
	var many []store.Match
	for i := range 500 {
		many = append(many, match(fmt.Sprintf("%d.txt", i), "", nil))
	}
	if hits, err := Find(fake{Found: many}, "x"); len(hits) != 100 || err != nil {
		t.Errorf("%d hits, %v", len(hits), err)
	}
}

func TestMistakeInTheQuery(t *testing.T) {
	_, err := Find(fake{}, "ladder and and")
	var mistake *query.Error
	if !errors.As(err, &mistake) || mistake.Position != 12 {
		t.Errorf("%v", err)
	}
}

func TestExcerpt(t *testing.T) {
	for _, c := range []struct{ text, want string }{
		{"The boat was late.\n The terrace was full.\n", "The terrace was full."},
		{"The boat was late.\nThe end.", "The boat was late."},
		{"", ""},
		{strings.Repeat("é", 201), strings.Repeat("é", 200) + "…"},
	} {
		if got := excerpt(c.text, []string{"terrace"}); got != c.want {
			t.Errorf("got %q, want %q", got, c.want)
		}
	}
}
