package core

import (
	"math"
	"slices"
	"strings"

	"example.org/aimee/query"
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
	Matches(owner Owner, node query.Node) (Matches, error)
}

// find answers the query of an owner and puts the hits in this order. For a mistake in the query, the error is a *query.Error.
func find(source Source, owner Owner, text string, order func(a, b Hit) int) ([]Hit, error) {
	node, err := query.Parse(text)
	if err != nil {
		return nil, err
	}
	return ranked(source, owner, node, order)
}

// ranked returns the documents that match, in this order.
func ranked(source Source, owner Owner, node query.Node, order func(a, b Hit) int) ([]Hit, error) {
	matches, err := source.Matches(owner, node)
	if err != nil {
		return nil, err
	}
	words := query.Wanted(node)
	var hits []Hit
	for _, match := range matches.Found {
		hits = append(hits, Hit{match.Name, match.Title, score(match, matches, words), excerpt(match.Text, words)})
	}
	slices.SortFunc(hits, order)
	return hits[:min(len(hits), most)], nil
}

// score adds up TF-IDF: the share of each word in the document, times the rarity of the word.
func score(match Match, matches Matches, words []string) float64 {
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
