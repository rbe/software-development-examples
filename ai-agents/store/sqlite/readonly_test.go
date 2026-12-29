package sqlite

import (
	"path/filepath"
	"testing"
	"time"

	"example.org/aimee/document"
)

func TestReadOnlyIsReadOnly(t *testing.T) {
	path := filepath.Join(t.TempDir(), "aimee.db")
	if store, err := OpenReadOnly(path, time.Now); err == nil {
		store.Close()
		t.Fatal("a missing database was opened")
	}
	writer, err := Open(path, time.Now)
	if err != nil {
		t.Fatal(err)
	}
	defer writer.Close()
	insert := func(store *Store, name string) error {
		d := document.Start(name)
		d.Read("Ladder\n\nIn the shed.")
		d.Index()
		return store.Insert(1, d)
	}
	if err := writer.SetUser("noor", "cold tea in the morning"); err != nil {
		t.Fatal(err)
	}
	if err := insert(writer, "ladder.txt"); err != nil {
		t.Fatal(err)
	}
	reader, err := OpenReadOnly(path, time.Now)
	if err != nil {
		t.Fatal(err)
	}
	defer reader.Close()
	if note, err := reader.Get(1, "ladder.txt"); err != nil || note.Text != "In the shed." {
		t.Errorf("got %v, %v", note, err)
	}
	if insert(reader, "second.txt") == nil || reader.Delete(1, "ladder.txt") == nil || reader.SetUser("eve", "cold tea in the morning") == nil {
		t.Error("the read-only store has changed something")
	}
	if number, err := writer.Len(); err != nil || number != 1 {
		t.Errorf("afterwards %d notes, %v", number, err)
	}
}
