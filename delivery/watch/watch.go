// Package watch notices new, changed and deleted notes by looking at a folder again and again.
package watch

import (
	"context"
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"time"
)

// State holds what a folder looked like: the name of each note and its stamp.
type State map[string]Stamp

// Stamp is what we compare to notice a change.
type Stamp struct {
	Size    int64
	Changed int64 // nanoseconds since 1970
}

// Change says what happened to a note: "new", "changed" or "deleted".
type Change struct {
	Kind, Name string
}

// Look returns the notes that are in the folder now.
func Look(folder string) (State, error) {
	files, err := os.ReadDir(folder)
	if err != nil {
		return nil, err
	}
	state := State{}
	for _, file := range files {
		name := file.Name()
		if ext := filepath.Ext(name); ext != ".txt" && ext != ".md" {
			continue
		}
		info, err := file.Info()
		if errors.Is(err, fs.ErrNotExist) {
			continue // deleted a moment ago
		}
		if err != nil {
			return nil, err
		}
		state[name] = Stamp{info.Size(), info.ModTime().UnixNano()}
	}
	return state, nil
}

// Compare returns the changes between two states, sorted by name.
func Compare(old, now State) []Change {
	var changes []Change
	for name, stamp := range now {
		before, known := old[name]
		if !known {
			changes = append(changes, Change{"new", name})
		} else if stamp != before {
			changes = append(changes, Change{"changed", name})
		}
	}
	for name := range old {
		if _, exists := now[name]; !exists {
			changes = append(changes, Change{"deleted", name})
		}
	}
	slices.SortFunc(changes, func(a, b Change) int {
		return strings.Compare(a.Name, b.Name)
	})
	return changes
}

// Folder looks at the folder at every interval and reports what is different from old.
// It returns nil when ctx ends, or the error if the folder cannot be read.
func Folder(ctx context.Context, folder string, every time.Duration, old State, report func(Change)) error {
	for {
		select {
		case <-ctx.Done():
			return nil
		case <-time.After(every):
		}
		now, err := Look(folder)
		if err != nil {
			return err
		}
		for _, change := range Compare(old, now) {
			report(change)
		}
		old = now
	}
}
