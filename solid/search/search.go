// Package search answers queries. It decides which documents come first and what is shown of them.
package search

import (
	"cmp"
	"math"
	"slices"
	"strings"

	"example.org/aimee/query"
	"example.org/aimee/store"
)

const (
	most    = 100 // hits
	longest = 200 // characters of an excerpt
)

// Hit is one document that a search has found.
type Hit struct {
	Source  string
	Title   string
	Score   float64
	Excerpt string
}

// Source is where the documents are.
type Source interface {
	Matches(node query.Node) (store.Matches, error)
}

// Find returns the best hits for a query, the best first. For a mistake in the query, the error is a *query.Error.
func Find(source Source, text string) ([]Hit, error) {
	node, err := query.Parse(text)
	if err != nil {
		return nil, err
	}
	matches, err := source.Matches(node)
	if err != nil {
		return nil, err
	}
	hits := rank(matches, query.Wanted(node))
	return hits[:min(len(hits), most)], nil
}

// rank puts the hits in the same order as ranking.py. Equal scores go by name.
func rank(matches store.Matches, words []string) []Hit {
	var hits []Hit
	for _, match := range matches.Found {
		hits = append(hits, Hit{match.Name, match.Title, score(match, matches, words), excerpt(match.Text, words)})
	}
	slices.SortFunc(hits, func(a, b Hit) int {
		return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.Source, b.Source))
	})
	return hits
}

// score adds up TF-IDF: the share of each word in the document, times the rarity of the word.
func score(match store.Match, matches store.Matches, words []string) float64 {
	sum := 0.0
	for _, word := range words {
		if share := match.Shares[word]; share > 0 {
			sum += share * math.Log(float64(matches.Documents)/float64(matches.With[word]))
		}
	}
	return sum
}

// excerpt returns the first line with one of the words, or else the first line.
func excerpt(text string, words []string) string {
	lines := strings.Split(text, "\n")
	best := lines[0]
	for _, line := range lines {
		if hasOne(line, words) {
			best = line
			break
		}
	}
	letters := []rune(strings.TrimSpace(best))
	if len(letters) > longest {
		return string(letters[:longest]) + "…"
	}
	return string(letters)
}

// hasOne reports whether at least one of the words is in the text.
func hasOne(text string, words []string) bool {
	return slices.ContainsFunc(query.Split(text), func(word string) bool { return slices.Contains(words, word) })
}
