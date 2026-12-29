package core

import (
	"context"
	"errors"
	"slices"
	"testing"
	"time"
)

func TestNewest(t *testing.T) {
	hits, err := Newest(fake{Found: []Match{
		match("plants.md", "", nil),
		match("2025-11-02-roof.txt", "", nil),
		match("2026-05-14-garden.txt", "", nil),
		match("2026-05-14-beds.txt", "", nil),
	}})(t.Context(), noor, "x")
	var names []string
	for _, hit := range hits {
		names = append(names, hit.Source)
	}
	want := []string{"2026-05-14-beds.txt", "2026-05-14-garden.txt", "2025-11-02-roof.txt", "plants.md"}
	if !slices.Equal(names, want) || err != nil {
		t.Errorf("got %v, %v, want %v", names, err, want)
	}
}

func TestMeasuredChangesNothing(t *testing.T) {
	broken := errors.New("no database")
	for _, c := range []struct {
		hits []Hit
		err  error
	}{{[]Hit{{Source: "a.txt"}, {Source: "b.txt"}}, nil}, {nil, broken}} {
		reported := -1
		way := Measured(func(context.Context, Owner, string) ([]Hit, error) { return c.hits, c.err },
			func(_ context.Context, hits int, took time.Duration) { reported = hits })
		hits, err := way(t.Context(), noor, "ladder")
		if !slices.Equal(hits, c.hits) || err != c.err || reported != len(c.hits) {
			t.Errorf("got %v, %v and a report of %d", hits, err, reported)
		}
	}
}

func TestWays(t *testing.T) {
	named := func(name string) Way {
		return func(context.Context, Owner, string) ([]Hit, error) { return []Hit{{Source: name}}, nil }
	}
	ways := Ways{"best": named("b"), "newest": named("n")}
	for name, want := range map[string]string{"": "b", "best": "b", "newest": "n"} {
		if hits, err := ways.Find(t.Context(), noor, name, "x"); err != nil || hits[0].Source != want {
			t.Errorf("%q: got %v, %v", name, hits, err)
		}
	}
	if _, err := ways.Find(t.Context(), noor, "oldest", "x"); !errors.Is(err, ErrUnknown) {
		t.Errorf("oldest: %v", err)
	}
}
