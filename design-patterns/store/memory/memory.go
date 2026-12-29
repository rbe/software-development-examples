// Package memory keeps notes in the memory of the program. They are gone when it ends.
package memory

import (
	"fmt"
	"io/fs"
	"sync"
	"time"

	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/store"
)

// Store holds notes. Make one with New.
type Store struct {
	clock func() time.Time
	lock  sync.RWMutex
	notes map[string]entry
}

type entry struct {
	note   store.Note
	counts map[string]int
	added  bool // by Add, so there is no file
}

// The compiler checks that nothing is missing.
var (
	_ store.Reader  = (*Store)(nil)
	_ store.Writer  = (*Store)(nil)
	_ store.Remover = (*Store)(nil)
)

// New returns an empty store. The clock says which day it is when a note is added.
func New(clock func() time.Time) *Store { return &Store{clock: clock, notes: map[string]entry{}} }

// Get keeps the contract of store.Reader.
func (s *Store) Get(name string) (store.Note, error) {
	s.lock.RLock()
	defer s.lock.RUnlock()
	found, ok := s.notes[name]
	if !ok {
		return store.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	return found.note, nil
}

// Matches keeps the contract of store.Reader. It looks at every note.
func (s *Store) Matches(node query.Node) (store.Matches, error) {
	s.lock.RLock()
	defer s.lock.RUnlock()
	matches := store.Matches{Documents: len(s.notes), With: map[string]int{}}
	words := query.Wanted(node)
	for _, word := range words {
		matches.With[word] = 0
		for _, e := range s.notes {
			if e.counts[word] > 0 {
				matches.With[word]++
			}
		}
	}
	for name, e := range s.notes {
		if query.Match(node, query.NewNote(query.DateOf(name), e.note.Title+"\n"+e.note.Text)) {
			matches.Found = append(matches.Found, store.Match{Note: e.note, Shares: e.shares(words)})
		}
	}
	return matches, nil
}

func (e entry) shares(words []string) map[string]float64 {
	all := 0
	for _, count := range e.counts {
		all += count
	}
	shares := map[string]float64{}
	for _, word := range words {
		shares[word] = float64(e.counts[word]) / float64(max(all, 1))
	}
	return shares
}

// Put keeps the contract of store.Writer.
func (s *Store) Put(d *document.Document) error {
	return store.Write(d, func(d *document.Document) error { return s.insert(d, false) })
}

// Add keeps the contract of store.Writer.
func (s *Store) Add(title, text string) (string, error) {
	return store.Add(s.clock(), title, text, func(d *document.Document) error { return s.insert(d, true) })
}

func (s *Store) insert(d *document.Document, added bool) error {
	s.lock.Lock()
	defer s.lock.Unlock()
	note := store.Note{Name: d.Name(), Title: d.Title(), Text: d.Text()}
	if old, taken := s.notes[note.Name]; taken && (added || old.added) {
		if !added && old.note == note {
			return nil // the same content is no conflict
		}
		return fmt.Errorf("note %q: %w", note.Name, fs.ErrExist)
	}
	s.notes[note.Name] = entry{note, d.Counts(), added}
	return nil
}

// Delete keeps the contract of store.Writer.
func (s *Store) Delete(name string) error {
	s.lock.Lock()
	defer s.lock.Unlock()
	delete(s.notes, name)
	return nil
}

// Remove keeps the contract of store.Remover.
func (s *Store) Remove(name string) (store.Note, error) {
	s.lock.Lock()
	defer s.lock.Unlock()
	found, ok := s.notes[name]
	if !ok {
		return store.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	if !found.added {
		return store.Note{}, store.ErrHasFile
	}
	delete(s.notes, name)
	return found.note, nil
}

// Restore keeps the contract of store.Remover.
func (s *Store) Restore(note store.Note) error {
	return store.Restore(note, func(d *document.Document) error { return s.insert(d, true) })
}
