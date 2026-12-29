package main

import (
	"errors"
	"io/fs"
	"testing"
	"time"

	"example.org/aimee/document"
	"example.org/aimee/store/memory"
)

func read(name, content string) *document.Document {
	d := document.Start(name)
	d.Read(content)
	return d
}

func TestABrokenFileTakesItsOldVersionAway(t *testing.T) {
	notes := memory.New(time.Now)
	folder := follower{notes}
	folder.take(read("a.txt", "Ladder\n\nIn the shed."))
	if note, err := notes.Get("a.txt"); note.Text != "In the shed." || err != nil {
		t.Fatalf("%+v %v", note, err)
	}
	folder.take(read("a.txt", "Caf\xe9"))
	if _, err := notes.Get("a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("the old version is still there: %v", err)
	}
}
