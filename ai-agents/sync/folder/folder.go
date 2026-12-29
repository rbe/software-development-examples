// Package folder keeps the notes and the journal of a sync.Replica in a folder. The journal is in
// the hidden folder .aimee-sync, one file for each note.
package folder

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"unicode/utf8"

	"example.org/aimee/sync"
)

const journal = ".aimee-sync"

// Folder is an open folder of notes. No name can lead out of it.
type Folder struct{ root *os.Root }

var (
	_ sync.Notes   = Folder{}
	_ sync.Journal = Folder{}
)

// Open opens a folder, which must exist. A mistyped path is no empty collection.
func Open(path string) (Folder, error) {
	root, err := os.OpenRoot(path)
	if err != nil {
		return Folder{}, err
	}
	if err := root.Mkdir(journal, 0o700); err != nil && !errors.Is(err, fs.ErrExist) {
		return Folder{}, errors.Join(err, root.Close())
	}
	return Folder{root}, nil
}

// Close closes the folder.
func (f Folder) Close() error { return f.root.Close() }

// Names returns the names of all notes. Other files stay on this device.
func (f Folder) Names() ([]string, error) { return f.names(".") }

func (f Folder) names(folder string) ([]string, error) {
	entries, err := fs.ReadDir(f.root.FS(), folder)
	if err != nil {
		return nil, err
	}
	var names []string
	for _, entry := range entries {
		if entry.Type().IsRegular() && sync.CheckName(entry.Name()) == nil {
			names = append(names, entry.Name())
		}
	}
	return names, nil
}

// Read returns the text of a note.
func (f Folder) Read(name string) (string, error) {
	text, err := f.read(name, sync.MaxText)
	if err == nil && !utf8.ValidString(text) {
		return "", errors.New("not in UTF-8")
	}
	return text, err
}

func (f Folder) read(name string, limit int64) (string, error) {
	file, err := f.root.Open(name)
	if err != nil {
		return "", err
	}
	defer file.Close()
	content, err := io.ReadAll(io.LimitReader(file, limit+1))
	if err == nil && int64(len(content)) > limit {
		err = errors.New("too large")
	}
	return string(content), err
}

// Write stores a note in one step: a reader sees the old text or the new one, never a half.
func (f Folder) Write(name, text string) error { return f.write(name, []byte(text), 0o644) }

func (f Folder) write(name string, content []byte, rights fs.FileMode) error {
	const draft = journal + "/draft"
	file, err := f.root.OpenFile(draft, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, rights)
	if err != nil {
		return err
	}
	_, err = file.Write(content)
	if err := errors.Join(err, file.Sync(), file.Close()); err != nil {
		return err
	}
	return f.root.Rename(draft, name)
}

// Remove deletes a note.
func (f Folder) Remove(name string) error { return f.root.Remove(name) }

// Load returns the changes in the journal.
func (f Folder) Load() ([]sync.Change, error) {
	names, err := f.names(journal)
	if err != nil {
		return nil, err
	}
	var changes []sync.Change
	for _, name := range names {
		text, err := f.read(journal+"/"+name, 8*sync.MaxText)
		if err != nil {
			return nil, err
		}
		var change sync.Change
		if err := json.Unmarshal([]byte(text), &change); err != nil {
			return nil, fmt.Errorf("%s/%s: %w", journal, name, err)
		}
		changes = append(changes, change)
	}
	return changes, nil
}

// Save writes one change into the journal.
func (f Folder) Save(change sync.Change) error {
	content, err := json.Marshal(change)
	if err != nil {
		return err
	}
	return f.write(journal+"/"+change.Name, content, 0o600)
}
