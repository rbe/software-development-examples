package core

import (
	"errors"
	"fmt"
	"math"
	"slices"
	"strings"
	"testing"

	"example.org/aimee/query"
)

const noor Owner = 1

// fake finds the same documents for every query and every owner. It needs no database.
type fake Matches

func (f fake) Matches(Owner, query.Node) (Matches, error) { return Matches(f), nil }

func match(name, text string, shares map[string]float64) Match {
	return Match{Note: Note{Name: name, Title: name, Text: text}, Shares: shares}
}

func TestOrder(t *testing.T) {
	hits, err := Best(fake{Documents: 8, With: map[string]int{"old": 1, "ladder": 4}, Found: []Match{
		match("d.txt", "", map[string]float64{"ladder": 0.5}),
		match("c.txt", "", map[string]float64{"ladder": 0.5}),
		match("b.txt", "", map[string]float64{"ladder": 0.25, "old": 0.25}),
	}})(t.Context(), noor, "ladder or old")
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
	var many []Match
	for i := range 500 {
		many = append(many, match(fmt.Sprintf("%d.txt", i), "", nil))
	}
	if hits, err := Best(fake{Found: many})(t.Context(), noor, "x"); len(hits) != 100 || err != nil {
		t.Errorf("%d hits, %v", len(hits), err)
	}
}

func TestMistakeInTheQuery(t *testing.T) {
	_, err := Best(fake{})(t.Context(), noor, "ladder and and")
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
