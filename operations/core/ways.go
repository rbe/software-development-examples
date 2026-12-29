package core

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"maps"
	"slices"
	"strings"
	"time"

	"example.org/aimee/query"
)

// Way is one way to search. It turns the query of an owner into hits, the one to show first in front.
// ctx ends when nobody waits for the answer any more.
type Way func(ctx context.Context, owner Owner, text string) ([]Hit, error)

// Best begins with the documents in which the words stand out most, like ranking.py. Equal scores go by name.
func Best(source Source) Way {
	return func(ctx context.Context, owner Owner, text string) ([]Hit, error) {
		return find(source, owner, text, byScore)
	}
}

// Newest begins with the latest date. Documents without a date come last.
func Newest(source Source) Way {
	return func(ctx context.Context, owner Owner, text string) ([]Hit, error) {
		return find(source, owner, text, byDate)
	}
}

func byScore(a, b Hit) int {
	return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.Source, b.Source))
}

func byDate(a, b Hit) int {
	return cmp.Or(cmp.Compare(query.DateOf(b.Source), query.DateOf(a.Source)), cmp.Compare(a.Source, b.Source))
}

// Measured searches like way. Afterwards it reports the number of hits and the time.
func Measured(way Way, report func(ctx context.Context, hits int, took time.Duration)) Way {
	return func(ctx context.Context, owner Owner, text string) ([]Hit, error) {
		start := time.Now()
		hits, err := way(ctx, owner, text)
		report(ctx, len(hits), time.Since(start))
		return hits, err
	}
}

// Ways holds the ways to search that a user can choose, by name.
type Ways map[string]Way

// ErrUnknown says that there is no way with this name.
var ErrUnknown = errors.New("no such way to search")

// Find searches in the way with this name. Without a name, it is "best".
func (w Ways) Find(ctx context.Context, owner Owner, name, text string) ([]Hit, error) {
	way, known := w[cmp.Or(name, "best")]
	if !known {
		return nil, fmt.Errorf("%w, choose one of these: %s", ErrUnknown, strings.Join(slices.Sorted(maps.Keys(w)), ", "))
	}
	return way(ctx, owner, text)
}
