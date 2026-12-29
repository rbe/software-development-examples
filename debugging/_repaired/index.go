// Package index finds the notes that match a query.
package index

import (
	"cmp"
	"log/slog"
	"maps"
	"slices"

	"example.org/practice/query"
)

// Index leads from each word to the notes with it.
type Index struct {
	notes map[string]query.Note
	names map[string][]string // for each word, the sorted names of its notes
}

// New returns an empty index.
func New() *Index {
	return &Index{notes: map[string]query.Note{}, names: map[string][]string{}}
}

// Put adds a note, or replaces the one with the same name.
func (x *Index) Put(name, text string) {
	x.Delete(name)
	note := query.NewNote(query.DateOf(name), text)
	x.notes[name] = note
	for word := range note.Words {
		names := x.names[word]
		place, _ := slices.BinarySearch(names, name)
		x.names[word] = slices.Insert(names, place, name)
	}
}

// Delete takes a note out. A name that is not there is no error.
func (x *Index) Delete(name string) {
	for word := range x.notes[name].Words {
		x.names[word] = slices.DeleteFunc(x.names[word], func(other string) bool { return other == name })
	}
	delete(x.notes, name)
}

// Search returns the names of the notes that match the query, sorted.
func (x *Index) Search(node query.Node) []string {
	return slices.Sorted(slices.Values(x.find(node)))
}

// Slowly returns the same as Search, but asks every single note.
func (x *Index) Slowly(node query.Node) []string {
	var found []string
	for _, name := range slices.Sorted(maps.Keys(x.notes)) {
		if query.Match(node, x.notes[name]) {
			found = append(found, name)
		}
	}
	return found
}

// find asks look and writes to the log what came out.
func (x *Index) find(node query.Node) []string {
	found := x.look(node)
	slog.Debug("find", "node", node, "found", len(found))
	return found
}

func (x *Index) look(node query.Node) []string {
	switch n := node.(type) {
	case query.Word:
		return x.names[n.Text]
	case query.And:
		return both(x.find(n.Left), x.find(n.Right))
	case query.Or:
		return either(x.find(n.Left), x.find(n.Right))
	}
	return x.Slowly(node) // "not" and the dates
}

// both returns the names that are in both lists.
func both(short, long []string) []string {
	if len(short) > len(long) {
		short, long = long, short
	}
	var found []string
	for _, name := range short {
		if _, known := slices.BinarySearch(long, name); known {
			found = append(found, name)
		}
	}
	return found
}

// either returns the names that are in at least one of the lists.
func either(left, right []string) []string {
	var found []string
	for len(left) > 0 && len(right) > 0 {
		switch cmp.Compare(left[0], right[0]) {
		case -1:
			found, left = append(found, left[0]), left[1:]
		case 1:
			found, right = append(found, right[0]), right[1:]
		default:
			found, left, right = append(found, left[0]), left[1:], right[1:]
		}
	}
	// At most one of the two still has names.
	return append(append(found, left...), right...)
}
