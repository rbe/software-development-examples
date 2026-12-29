package search

import (
	"cmp"
	"errors"
	"time"

	"example.org/aimee/query"
)

// Way is one way to search. It turns a query into hits, the one to show first in front.
type Way func(text string) ([]Hit, error)

// Best begins with the documents in which the words stand out most, like ranking.py. Equal scores go by name.
func Best(source Source) Way {
	return func(text string) ([]Hit, error) { return find(source, text, byScore) }
}

// Newest begins with the latest date. Documents without a date come last.
func Newest(source Source) Way {
	return func(text string) ([]Hit, error) { return find(source, text, byDate) }
}

func byScore(a, b Hit) int {
	return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.Source, b.Source))
}

func byDate(a, b Hit) int {
	return cmp.Or(cmp.Compare(query.DateOf(b.Source), query.DateOf(a.Source)), cmp.Compare(a.Source, b.Source))
}

// Measured searches like way. Afterwards it reports the number of hits and the time.
func Measured(way Way, report func(hits int, took time.Duration)) Way {
	return func(text string) ([]Hit, error) {
		start := time.Now()
		hits, err := way(text)
		report(len(hits), time.Since(start))
		return hits, err
	}
}

// Ways holds the ways to search that a user can choose, by name.
type Ways map[string]Way

// ErrUnknown says that there is no way with this name.
var ErrUnknown = errors.New(`choose "best" or "newest"`)

// Find searches in the way with this name. Without a name, it is "best".
func (w Ways) Find(name, text string) ([]Hit, error) {
	way, known := w[cmp.Or(name, "best")]
	if !known {
		return nil, ErrUnknown
	}
	return way(text)
}
