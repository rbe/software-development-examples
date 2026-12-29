package folder

import (
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"testing"

	"example.org/aimee/sync"
)

func open(t *testing.T) (string, Folder) {
	t.Helper()
	path := t.TempDir()
	f, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { f.Close() })
	return path, f
}

func TestNotes(t *testing.T) {
	path, f := open(t)
	if err := errors.Join(f.Write("a.txt", "Café"), f.Write("a.txt", "Café, twice"),
		os.WriteFile(filepath.Join(path, "aimee.py"), nil, 0o600), os.WriteFile(filepath.Join(path, "bad.txt"), []byte("Caf\xe9"), 0o600)); err != nil {
		t.Fatal(err)
	}
	if names, err := f.Names(); !reflect.DeepEqual(names, []string{"a.txt", "bad.txt"}) || err != nil {
		t.Errorf("%v %v", names, err)
	}
	if text, err := f.Read("a.txt"); text != "Café, twice" || err != nil {
		t.Errorf("%q %v", text, err)
	}
	if _, err := f.Read("bad.txt"); err == nil {
		t.Error("a damaged note was read")
	}
	if err := f.Remove("a.txt"); err != nil {
		t.Error(err)
	}
	if _, err := f.Read("a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Error(err)
	}
}

func TestNoWayOut(t *testing.T) {
	_, f := open(t)
	if err := f.Write("../out.txt", "x"); err == nil {
		t.Error("a note was written outside of the folder")
	}
}

func TestJournal(t *testing.T) {
	_, f := open(t)
	want := sync.Change{State: sync.State{ID: sync.ID{Time: 3, Device: "workshop"}, Version: sync.Version{"workshop": 3, "train": 2}}, Name: "a.txt", Text: "x"}
	if err := f.Save(want); err != nil {
		t.Fatal(err)
	}
	if got, err := f.Load(); err != nil || len(got) != 1 || !reflect.DeepEqual(got[0], want) {
		t.Errorf("%+v %v", got, err)
	}
}

func TestADamagedNoteIsNotTakenForDeleted(t *testing.T) {
	path, f := open(t)
	r, err := sync.Open("workshop", f, f)
	if err != nil {
		t.Fatal(err)
	}
	f.Write("a.txt", "Café")
	r.States()
	os.WriteFile(filepath.Join(path, "a.txt"), []byte("Caf\xe9"), 0o600)
	states, leftOut, err := r.States()
	if len(states) != 0 || leftOut == nil || err != nil {
		t.Errorf("%v %v %v", states, leftOut, err)
	}
	if journal, err := f.Load(); len(journal) != 1 || journal[0].Deleted || journal[0].Text != "Café" {
		t.Errorf("%+v %v", journal, err)
	}
}
