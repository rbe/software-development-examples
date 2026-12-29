// Package index finds the notes that match a query. Several goroutines may use an Index at once.
package index

import (
	"cmp"
	"maps"
	"math"
	"slices"
	"sync"

	"example.org/aimee/query"
)

// Index is an inverted index: it leads from each word to the notes with it.
type Index struct {
	lock  sync.RWMutex // protects both maps
	notes map[string]entry
	names map[string][]string // for each word, the names of its notes
}

type entry struct {
	query.Note
	text   string
	counts map[string]int // how often each word is in the text
	total  int            // the number of all words
}

// New returns an empty index.
func New() *Index {
	return &Index{notes: map[string]entry{}, names: map[string][]string{}}
}

// Put adds a note, or replaces the one with the same name.
func (x *Index) Put(name, text string) {
	// This takes longest and needs no lock.
	note := entry{query.NewNote(query.DateOf(name), text), text, map[string]int{}, 0}
	for _, word := range query.Split(text) {
		note.counts[word]++
		note.total++
	}

	x.lock.Lock()
	defer x.lock.Unlock()
	x.remove(name)
	x.notes[name] = note
	for word := range note.Words {
		x.names[word] = append(x.names[word], name)
	}
}

// Delete takes a note out. A name that is not there is no error.
func (x *Index) Delete(name string) {
	x.lock.Lock()
	defer x.lock.Unlock()
	x.remove(name)
}

// remove needs the lock: only Put and Delete call it.
func (x *Index) remove(name string) {
	for word := range x.notes[name].Words {
		x.names[word] = slices.DeleteFunc(x.names[word], func(other string) bool { return other == name })
		if len(x.names[word]) == 0 {
			delete(x.names, word)
		}
	}
	delete(x.notes, name)
}

// Len returns the number of notes.
func (x *Index) Len() int {
	x.lock.RLock()
	defer x.lock.RUnlock()
	return len(x.notes)
}

// Search returns the names of the notes that match the query, sorted.
func (x *Index) Search(node query.Node) []string {
	x.lock.RLock()
	defer x.lock.RUnlock()
	return slices.Sorted(maps.Keys(x.find(node)))
}

// Text returns the text of a note, and whether there is a note with this name.
func (x *Index) Text(name string) (text string, known bool) {
	x.lock.RLock()
	defer x.lock.RUnlock()
	note, known := x.notes[name]
	return note.text, known
}

// Found is a note that matches a query.
type Found struct {
	Name, Text string
	Score      float64
}

// Rank returns the notes that match the query, the best first, like order in ranking.py.
func (x *Index) Rank(node query.Node) []Found {
	words := query.Wanted(node)
	x.lock.RLock()
	defer x.lock.RUnlock()
	var found []Found
	for name := range x.find(node) {
		note, score := x.notes[name], 0.0
		for _, word := range words {
			if share := float64(note.counts[word]) / float64(max(note.total, 1)); share > 0 {
				score += share * math.Log(float64(len(x.notes))/float64(len(x.names[word])))
			}
		}
		found = append(found, Found{name, note.text, score})
	}
	slices.SortFunc(found, func(a, b Found) int {
		return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.Name, b.Name))
	})
	return found
}

// find needs the lock. It walks the tree and returns a new set of names.
func (x *Index) find(node query.Node) map[string]bool {
	found := map[string]bool{}
	switch n := node.(type) {
	case query.Word:
		for _, name := range x.names[n.Text] {
			found[name] = true
		}
	case query.And:
		left, right := x.find(n.Left), x.find(n.Right)
		for name := range left {
			if right[name] {
				found[name] = true
			}
		}
	case query.Or:
		found = x.find(n.Left)
		maps.Copy(found, x.find(n.Right))
	default: // "not" and the dates: look at every note
		for name, note := range x.notes {
			if query.Match(node, note.Note) {
				found[name] = true
			}
		}
	}
	return found
}
