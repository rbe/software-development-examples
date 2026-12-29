// Package index finds the notes that match a query. Several goroutines may use an Index at once.
package index

import (
	"maps"
	"slices"
	"sync"

	"example.org/aimee/query"
)

// Index is an inverted index: it leads from each word to the notes with it.
type Index struct {
	lock  sync.RWMutex // protects both maps
	notes map[string]query.Note
	names map[string][]string // for each word, the names of its notes
}

// New returns an empty index.
func New() *Index {
	return &Index{notes: map[string]query.Note{}, names: map[string][]string{}}
}

// Put adds a note, or replaces the one with the same name.
func (x *Index) Put(name, text string) {
	note := query.NewNote(query.DateOf(name), text) // takes longest, needs no lock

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
			if query.Match(node, note) {
				found[name] = true
			}
		}
	}
	return found
}
