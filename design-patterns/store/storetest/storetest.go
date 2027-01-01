// Package storetest is the contract of a store, written as a test. Every store has to pass it.
package storetest

import (
	"errors"
	"fmt"
	"io/fs"
	"maps"
	"math/rand/v2"
	"slices"
	"strings"
	"sync"
	"testing"

	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/store"
)

// Store is what a complete store can do.
type Store interface {
	store.Reader
	store.Writer
	store.Remover
}

// Test checks a kind of store. The function open returns a new, empty one each time.
func Test(t *testing.T, open func(*testing.T) Store) {
	for _, part := range []struct {
		name  string
		check func(*testing.T, func(*testing.T) Store)
	}{
		{"same answers as query.Match", sameAnswersAsMatch},
		{"numbers for the order", numbersForTheOrder},
		{"put takes only indexed ones", putTakesOnlyIndexedDocuments},
		{"replace and delete", replaceAndDelete},
		{"add at the same time", addAtTheSameTime},
		{"a file does not replace a note", aFileDoesNotReplaceANoteWithoutFile},
		{"remove and restore", removeAndRestore},
	} {
		t.Run(part.name, func(t *testing.T) { part.check(t, open) })
	}
}

// content returns a document that is ready for the store.
func content(name, text string) *document.Document {
	d := document.Start(name)
	d.Read(text)
	d.Index()
	return d
}

func put(t *testing.T, s Store, name, text string) {
	t.Helper()
	d := content(name, text)
	if err := s.Put(d); err != nil || d.State() != document.Searchable {
		t.Fatal(d.State(), err)
	}
}

// found returns the names of the documents that match, sorted.
func found(t *testing.T, s Store, node query.Node) []string {
	t.Helper()
	matches, err := s.Matches(node)
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, match := range matches.Found {
		names = append(names, match.Name)
	}
	slices.Sort(names)
	return names
}

func search(t *testing.T, s Store, text string) []string {
	t.Helper()
	node, err := query.Parse(text)
	if err != nil {
		t.Fatal(err)
	}
	return found(t, s, node)
}

var texts = map[string]string{
	"2026-01-25-winter.txt": "The terrace in winter\n\nIt is glazed.",
	"2026-05-14-garden.txt": "Beer garden\n\nThe terrace is by the river. The river is loud.",
	"2026-05-23-boards.txt": "Terrace boards\n\nNew boards for the terrace.",
	"river.txt":             "The river\n\nNobody knows when.",
	"plants.md":             "Plants for a garden in winter",
}

// randomQuery builds a tree with at most depth levels below its root.
func randomQuery(depth int) query.Node {
	words := []string{"terrace", "the", "winter", "garden", "river", "is", "nowhere"}
	kind := rand.IntN(7)
	if depth == 0 {
		kind = rand.IntN(4)
	}
	switch kind {
	case 0, 1:
		return query.Word{Text: words[rand.IntN(len(words))]}
	case 2:
		return query.Since{Date: fmt.Sprintf("2026-%02d", 1+rand.IntN(6))}
	case 3:
		return query.Before{Date: fmt.Sprintf("2026-%02d-14", 1+rand.IntN(6))}
	case 4:
		return query.Not{Inner: randomQuery(depth - 1)}
	case 5:
		return query.And{Left: randomQuery(depth - 1), Right: randomQuery(depth - 1)}
	}
	return query.Or{Left: randomQuery(depth - 1), Right: randomQuery(depth - 1)}
}

// query.Match looks at one note after the other, without a database. Both must agree.
func sameAnswersAsMatch(t *testing.T, open func(*testing.T) Store) {
	s := open(t)
	for name, text := range texts {
		put(t, s, name, text)
	}
	for range 1000 {
		node := randomQuery(4)
		var want []string
		for name, text := range texts {
			if query.Match(node, query.NewNote(query.DateOf(name), text)) {
				want = append(want, name)
			}
		}
		slices.Sort(want)
		if got := found(t, s, node); !slices.Equal(got, want) {
			t.Fatalf("%s: got %v, want %v", node, got, want)
		}
	}
}

func numbersForTheOrder(t *testing.T, open func(*testing.T) Store) {
	s := open(t)
	put(t, s, "a.txt", "Old ladder\n\nold paint")
	put(t, s, "b.txt", "Ladder")
	put(t, s, "c.txt", "Chairs")
	matches, err := s.Matches(query.And{Left: query.Word{Text: "old"}, Right: query.Word{Text: "ladder"}})
	if err != nil || len(matches.Found) != 1 {
		t.Fatal(matches, err)
	}
	want := map[string]float64{"old": 0.5, "ladder": 0.25}
	if got := matches.Found[0].Shares; !maps.Equal(got, want) {
		t.Errorf("shares: %v", got)
	}
	if matches.Documents != 3 || !maps.Equal(matches.With, map[string]int{"old": 1, "ladder": 2}) {
		t.Errorf("%d documents, %v", matches.Documents, matches.With)
	}
}

// A search never sees a document that has skipped a step, and a refused one says why.
func putTakesOnlyIndexedDocuments(t *testing.T, open func(*testing.T) Store) {
	s := open(t)
	d := document.Start("a.txt")
	d.Read("Ladder")
	func() {
		defer func() {
			if recover() == nil {
				t.Error("Put took a document that is only read")
			}
		}()
		s.Put(d)
	}()
	if matches, err := s.Matches(query.Word{Text: "ladder"}); matches.Documents != 0 || err != nil {
		t.Errorf("%d documents, %v", matches.Documents, err)
	}
}

func replaceAndDelete(t *testing.T, open func(*testing.T) Store) {
	s := open(t)
	for _, text := range []string{"Old\n\nold words", "New\n\nnew words"} {
		put(t, s, "a.txt", text)
	}
	if hits := search(t, s, "old"); len(hits) != 0 {
		t.Errorf("the old text is still found: %v", hits)
	}
	if note, err := s.Get("a.txt"); err != nil || note != (store.Note{Name: "a.txt", Title: "New", Text: "new words"}) {
		t.Errorf("%+v %v", note, err)
	}
	if err := errors.Join(s.Delete("a.txt"), s.Delete("a.txt")); err != nil {
		t.Error(err)
	}
	if _, err := s.Get("a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("after Delete: %v", err)
	}
}

func addAtTheSameTime(t *testing.T, open func(*testing.T) Store) {
	s := open(t)
	var group sync.WaitGroup
	for range 5 { // all want the same name, so the fifth may need five attempts
		group.Go(func() {
			if _, err := s.Add("../Wash the car", "Today."); err != nil {
				t.Error(err)
			}
			search(t, s, "car")
		})
	}
	group.Wait()
	if hits := search(t, s, "car"); len(hits) != 5 || strings.Contains(hits[0], "/") {
		t.Errorf("%d notes: %v", len(hits), hits)
	}
}

func aFileDoesNotReplaceANoteWithoutFile(t *testing.T, open func(*testing.T) Store) {
	s := open(t)
	name, err := s.Add("Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	d := content(name, "Ladder\n\nIn the cellar.")
	if err := s.Put(d); !errors.Is(err, fs.ErrExist) || d.State() != document.Failed || d.Problem() != err {
		t.Errorf("Put: %v, and the document is %s", err, d.State())
	}
	if note, err := s.Get(name); note.Text != "In the shed." || err != nil {
		t.Errorf("%+v %v", note, err)
	}
	put(t, s, name, "Ladder\n\nIn the shed.") // the same content is no conflict
}

func removeAndRestore(t *testing.T, open func(*testing.T) Store) {
	s := open(t)
	put(t, s, "file.txt", "Chairs")
	name, err := s.Add("Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	note, err := s.Remove(name)
	if err != nil || note != (store.Note{Name: name, Title: "Ladder", Text: "In the shed."}) {
		t.Errorf("Remove: %+v %v", note, err)
	}
	if hits := search(t, s, "ladder"); len(hits) != 0 {
		t.Errorf("a removed note is found: %v", hits)
	}
	if _, err := s.Remove(name); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("a second Remove: %v", err)
	}
	if _, err := s.Remove("file.txt"); !errors.Is(err, store.ErrHasFile) {
		t.Errorf("Remove for a file: %v", err)
	}
	if err := s.Restore(note); err != nil {
		t.Error(err)
	}
	if hits := search(t, s, "ladder"); !slices.Equal(hits, []string{name}) {
		t.Errorf("after Restore: %v", hits)
	}
	if _, err := s.Remove(name); err != nil {
		t.Errorf("a restored note has turned into a file: %v", err)
	}
	put(t, s, name, "Another ladder")
	if err := s.Restore(note); !errors.Is(err, fs.ErrExist) {
		t.Errorf("Restore although the name is taken: %v", err)
	}
}
