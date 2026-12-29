// Package sync keeps the notes of several devices alike, even if some of them have no network for
// a while. It knows neither files nor HTTP: the packages sync/folder and sync/wire bring them.
package sync

import (
	"errors"
	"fmt"
	"io/fs"
	"maps"
	"slices"
	"sync"
)

// Notes is the place where people read and change their notes.
type Notes interface {
	Names() ([]string, error)
	Read(name string) (string, error) // the error is fs.ErrNotExist if the note is gone
	Write(name, text string) error
	Remove(name string) error
}

// Journal remembers the last change of every note, deletions included, when the program ends.
type Journal interface {
	Load() ([]Change, error)
	Save(change Change) error
}

// Outcome says what a delivered change has done.
type Outcome string

const (
	Known    Outcome = "known"    // nothing new: older, or delivered before
	Taken    Outcome = "taken"    // it replaced what was there
	Conflict Outcome = "conflict" // both sides had changed the note, both texts are kept
)

// Replica is the copy of the notes on one device. Several goroutines may use it at once.
type Replica struct {
	device  string
	notes   Notes
	journal Journal

	lock   sync.Mutex // guards what follows
	time   int        // the logical clock: the highest time that this device has seen
	latest map[string]Change
}

// Open returns the replica of this device with what its journal remembers.
func Open(device string, notes Notes, journal Journal) (*Replica, error) {
	if err := CheckDevice(device); err != nil {
		return nil, err
	}
	changes, err := journal.Load()
	if err != nil {
		return nil, err
	}
	r := &Replica{device: device, notes: notes, journal: journal, latest: map[string]Change{}}
	for _, change := range changes {
		r.latest[change.Name] = change
		r.seen(change.Version)
	}
	return r, nil
}

func (r *Replica) seen(version Version) {
	for _, time := range version {
		r.time = max(r.time, time)
	}
}

// States looks for notes that somebody has written or deleted here, and returns the state of
// every note. A note that cannot be read is left out, so that nobody takes it for deleted.
func (r *Replica) States() (states map[string]State, leftOut, err error) {
	r.lock.Lock()
	defer r.lock.Unlock()
	names, err := r.notes.Names()
	if err != nil {
		return nil, nil, err
	}
	all := maps.Clone(r.latest)
	for _, name := range names {
		all[name] = Change{}
	}
	states = map[string]State{}
	for _, name := range slices.Sorted(maps.Keys(all)) {
		if err := r.notice(name); err != nil {
			leftOut = errors.Join(leftOut, err)
			continue
		}
		states[name] = r.latest[name].State
	}
	return states, leftOut, nil
}

// notice compares a note with its last known change. A difference is a new change, made here.
func (r *Replica) notice(name string) error {
	old, known := r.latest[name]
	now := Change{Name: name}
	text, err := r.notes.Read(name)
	switch {
	case errors.Is(err, fs.ErrNotExist):
		now.Deleted = true
	case err != nil:
		return fmt.Errorf("%s: %w", name, err)
	default:
		now.Text = text
	}
	if known && now.same(old) || !known && now.Deleted {
		return nil
	}
	now.ID = ID{r.time + 1, r.device}
	now.Version = old.Version.With(Version{r.device: r.time + 1}) // never changes an old map
	return r.remember(now)
}

func (r *Replica) remember(change Change) error {
	if err := r.journal.Save(change); err != nil {
		return err
	}
	r.latest[change.Name] = change
	r.seen(change.Version)
	return nil
}

// Get returns the last change of a note. The error is fs.ErrNotExist if there never was one.
func (r *Replica) Get(name string) (Change, error) {
	if err := CheckName(name); err != nil {
		return Change{}, fmt.Errorf("%w: %w", err, fs.ErrNotExist)
	}
	r.lock.Lock()
	defer r.lock.Unlock()
	if err := r.notice(name); err != nil {
		return Change{}, err
	}
	change, known := r.latest[name]
	if !known {
		return Change{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	return change, nil
}

// ErrRefused says that a delivered change breaks the rules, so sending it again is of no use.
var ErrRefused = errors.New("refused")

// Receive takes over a change from another device. It may arrive late, in any order and many times.
func (r *Replica) Receive(change Change) (Outcome, error) {
	if err := change.check(); err != nil {
		return "", fmt.Errorf("%w: %w", ErrRefused, err)
	}
	r.lock.Lock()
	defer r.lock.Unlock()
	return r.receive(change)
}

func (r *Replica) receive(change Change) (Outcome, error) {
	if err := r.notice(change.Name); err != nil { // somebody may have written here a moment ago
		return "", err
	}
	r.seen(change.Version)
	mine := r.latest[change.Name]
	if mine.Covers(change.State) {
		return Known, nil
	}
	if change.Covers(mine.State) {
		return Taken, r.replace(mine, change)
	}
	winner, lost := merge(mine, change)
	if lost == nil {
		return Taken, r.replace(mine, winner)
	}
	if _, err := r.receive(*lost); err != nil { // the copy first, so that no moment has only one text
		return "", err
	}
	return Conflict, r.replace(mine, winner)
}

// replace writes the note first and the journal second. If the power fails in between, the note
// looks as if it had been written here, which does no harm. The other way round, the old text would
// look like a new change and win.
func (r *Replica) replace(old, change Change) error {
	var err error
	switch {
	case change.same(old) && old.Name != "":
	case change.Deleted && old.Name == "":
	case change.Deleted:
		err = r.notes.Remove(change.Name)
	default:
		err = r.notes.Write(change.Name, change.Text)
	}
	if err != nil {
		return err
	}
	return r.remember(change)
}
