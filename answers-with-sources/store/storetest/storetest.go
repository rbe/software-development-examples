// Package storetest is the contract of core.Notes, written as a test. Every place for notes has to pass it.
package storetest

import (
	"errors"
	"fmt"
	"io/fs"
	"maps"
	"math/rand/v2"
	"reflect"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"testing"

	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/query"
)

// Two owners. A place that knows its users has to have two with these numbers.
const (
	noor core.Owner = 1
	ben  core.Owner = 2
)

// Test checks a kind of core.Notes. The function open returns a new, empty one each time.
func Test(t *testing.T, open func(*testing.T) core.Notes) {
	for _, part := range []struct {
		name  string
		check func(*testing.T, func(*testing.T) core.Notes)
	}{
		{"same answers as query.Match", sameAnswersAsMatch},
		{"numbers for the order", numbersForTheOrder},
		{"replace and delete", replaceAndDelete},
		{"insert at the same time", insertAtTheSameTime},
		{"a file does not replace a note", aFileDoesNotReplaceANoteWithoutFile},
		{"remove", remove},
		{"others change nothing", othersChangeNothing},
		{"the same name twice", theSameNameTwice},
	} {
		t.Run(part.name, func(t *testing.T) { part.check(t, open) })
	}
}

// content returns a document that is ready for the core.
func content(name, text string) *document.Document {
	d := document.Start(name)
	d.Read(text)
	d.Index()
	return d
}

func insert(t *testing.T, s core.Notes, name, text string) {
	t.Helper()
	if err := s.Insert(noor, content(name, text)); err != nil {
		t.Fatal(err)
	}
}

func put(t *testing.T, s core.Notes, name, text string) {
	t.Helper()
	if err := s.Put(noor, content(name, text)); err != nil {
		t.Fatal(err)
	}
}

// found returns the names of the documents that match, sorted.
func found(t *testing.T, s core.Notes, node query.Node) []string {
	t.Helper()
	matches, err := s.Matches(noor, node)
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

func search(t *testing.T, s core.Notes, text string) []string {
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
func sameAnswersAsMatch(t *testing.T, open func(*testing.T) core.Notes) {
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

func numbersForTheOrder(t *testing.T, open func(*testing.T) core.Notes) {
	s := open(t)
	put(t, s, "a.txt", "Old ladder\n\nold paint")
	put(t, s, "b.txt", "Ladder")
	put(t, s, "c.txt", "Chairs")
	matches, err := s.Matches(noor, query.And{Left: query.Word{Text: "old"}, Right: query.Word{Text: "ladder"}})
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

func replaceAndDelete(t *testing.T, open func(*testing.T) core.Notes) {
	s := open(t)
	for _, text := range []string{"Old\n\nold words", "New\n\nnew words"} {
		put(t, s, "a.txt", text)
	}
	if hits := search(t, s, "old"); len(hits) != 0 {
		t.Errorf("the old text is still found: %v", hits)
	}
	if note, err := s.Get(noor, "a.txt"); err != nil || note != (core.Note{Name: "a.txt", Title: "New", Text: "new words"}) {
		t.Errorf("%+v %v", note, err)
	}
	if err := errors.Join(s.Delete(noor, "a.txt"), s.Delete(noor, "a.txt")); err != nil {
		t.Error(err)
	}
	if _, err := s.Get(noor, "a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("after Delete: %v", err)
	}
}

// Of many documents with one name, exactly one gets in.
func insertAtTheSameTime(t *testing.T, open func(*testing.T) core.Notes) {
	s := open(t)
	var group sync.WaitGroup
	var stored atomic.Int32
	for range 20 {
		group.Go(func() {
			if err := s.Insert(noor, content("car.txt", "Wash the car")); err == nil {
				stored.Add(1)
			} else if !errors.Is(err, fs.ErrExist) {
				t.Error(err)
			}
			search(t, s, "car")
		})
	}
	group.Wait()
	if hits := search(t, s, "car"); stored.Load() != 1 || len(hits) != 1 {
		t.Errorf("%d stored, found: %v", stored.Load(), hits)
	}
}

func aFileDoesNotReplaceANoteWithoutFile(t *testing.T, open func(*testing.T) core.Notes) {
	s := open(t)
	insert(t, s, "a.txt", "Ladder\n\nIn the shed.")
	if err := s.Put(noor, content("a.txt", "Ladder\n\nIn the cellar.")); !errors.Is(err, fs.ErrExist) {
		t.Errorf("Put: %v", err)
	}
	if note, err := s.Get(noor, "a.txt"); note.Text != "In the shed." || err != nil {
		t.Errorf("%+v %v", note, err)
	}
	put(t, s, "a.txt", "Ladder\n\nIn the shed.") // the same content is no conflict
}

func remove(t *testing.T, open func(*testing.T) core.Notes) {
	s := open(t)
	put(t, s, "file.txt", "Chairs")
	insert(t, s, "a.txt", "Ladder\n\nIn the shed.")
	note, err := s.Remove(noor, "a.txt")
	if err != nil || note != (core.Note{Name: "a.txt", Title: "Ladder", Text: "In the shed."}) {
		t.Errorf("Remove: %+v %v", note, err)
	}
	if hits := search(t, s, "ladder"); len(hits) != 0 {
		t.Errorf("a removed note is found: %v", hits)
	}
	if _, err := s.Remove(noor, "a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("a second Remove: %v", err)
	}
	if _, err := s.Remove(noor, "file.txt"); !errors.Is(err, core.ErrHasFile) {
		t.Errorf("Remove for a file: %v", err)
	}
	insert(t, s, "a.txt", "Ladder\n\nIn the shed.")
	if _, err := s.Remove(noor, "a.txt"); err != nil {
		t.Errorf("a note that was inserted again has turned into a file: %v", err)
	}
}

// The answers for noor must be the same, to the last number, whether ben has notes or not.
func othersChangeNothing(t *testing.T, open func(*testing.T) core.Notes) {
	alone, shared := open(t), open(t)
	for name, text := range texts {
		put(t, alone, name, text)
		put(t, shared, name, text)
		if err := shared.Insert(ben, content("ben-"+name, text+" Nowhere is this terrace.")); err != nil {
			t.Fatal(err)
		}
	}
	for range 300 {
		node := randomQuery(4)
		want, err1 := alone.Matches(noor, node)
		got, err2 := shared.Matches(noor, node)
		for _, found := range [][]core.Match{want.Found, got.Found} {
			slices.SortFunc(found, func(a, b core.Match) int { return strings.Compare(a.Name, b.Name) })
		}
		if err1 != nil || err2 != nil || !reflect.DeepEqual(got, want) {
			t.Fatalf("%s: with ben %d found, %d documents, %v; alone %d, %d, %v", node,
				len(got.Found), got.Documents, got.With, len(want.Found), want.Documents, want.With)
		}
	}
}

func theSameNameTwice(t *testing.T, open func(*testing.T) core.Notes) {
	s := open(t)
	insert(t, s, "a.txt", "Ladder\n\nIn the shed.")
	if _, err := s.Get(ben, "a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("ben reads a note of noor: %v", err)
	}
	if _, err := s.Remove(ben, "a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("ben removes a note of noor: %v", err)
	}
	if err := s.Insert(ben, content("a.txt", "Plan\n\nA ladder for noor.")); err != nil {
		t.Errorf("ben learns that the name is taken: %v", err)
	}
	if err := s.Delete(ben, "a.txt"); err != nil {
		t.Error(err)
	}
	if note, err := s.Get(noor, "a.txt"); note.Title != "Ladder" || err != nil {
		t.Errorf("the note of noor: %+v %v", note, err)
	}
}
