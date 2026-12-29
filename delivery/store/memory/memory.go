// Package memory keeps notes in the memory of the program. They are gone when it ends.
package memory

import (
	"fmt"
	"io/fs"
	"sync"

	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/query"
)

// Store holds notes. Make one with New.
type Store struct {
	lock  sync.RWMutex
	notes map[key]entry
}

// Two owners may use the same name.
type key struct {
	owner core.Owner
	name  string
}

type entry struct {
	note   core.Note
	counts map[string]int
	added  bool // by Insert, so there is no file
}

// The compiler checks that nothing is missing.
var _ core.Notes = (*Store)(nil)

// New returns an empty store.
func New() *Store { return &Store{notes: map[key]entry{}} }

// Get keeps the contract of core.Reader.
func (s *Store) Get(owner core.Owner, name string) (core.Note, error) {
	s.lock.RLock()
	defer s.lock.RUnlock()
	found, ok := s.notes[key{owner, name}]
	if !ok {
		return core.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	return found.note, nil
}

// Matches keeps the contract of core.Reader. It looks at every note of the owner.
func (s *Store) Matches(owner core.Owner, node query.Node) (core.Matches, error) {
	s.lock.RLock()
	defer s.lock.RUnlock()
	words := query.Wanted(node)
	matches := core.Matches{With: map[string]int{}}
	for _, word := range words {
		matches.With[word] = 0
	}
	for k, e := range s.notes {
		if k.owner != owner {
			continue
		}
		matches.Documents++
		for _, word := range words {
			if e.counts[word] > 0 {
				matches.With[word]++
			}
		}
		if query.Match(node, query.NewNote(query.DateOf(k.name), e.note.Title+"\n"+e.note.Text)) {
			matches.Found = append(matches.Found, core.Match{Note: e.note, Shares: e.shares(words)})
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

// Put keeps the contract of core.Writer.
func (s *Store) Put(owner core.Owner, d *document.Document) error {
	return s.insert(owner, d, false)
}

// Insert keeps the contract of core.Writer.
func (s *Store) Insert(owner core.Owner, d *document.Document) error {
	return s.insert(owner, d, true)
}

func (s *Store) insert(owner core.Owner, d *document.Document, added bool) error {
	s.lock.Lock()
	defer s.lock.Unlock()
	note := core.Note{Name: d.Name(), Title: d.Title(), Text: d.Text()}
	if old, taken := s.notes[key{owner, note.Name}]; taken && (added || old.added) {
		if !added && old.note == note {
			return nil // the same content is no conflict
		}
		return fmt.Errorf("note %q: %w", note.Name, fs.ErrExist)
	}
	s.notes[key{owner, note.Name}] = entry{note, d.Counts(), added}
	return nil
}

// Delete keeps the contract of core.Writer.
func (s *Store) Delete(owner core.Owner, name string) error {
	s.lock.Lock()
	defer s.lock.Unlock()
	delete(s.notes, key{owner, name})
	return nil
}

// Remove keeps the contract of core.Remover.
func (s *Store) Remove(owner core.Owner, name string) (core.Note, error) {
	s.lock.Lock()
	defer s.lock.Unlock()
	found, ok := s.notes[key{owner, name}]
	if !ok {
		return core.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	if !found.added {
		return core.Note{}, core.ErrHasFile
	}
	delete(s.notes, key{owner, name})
	return found.note, nil
}
