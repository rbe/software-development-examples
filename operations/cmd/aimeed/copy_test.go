package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
	"time"

	"example.org/aimee/store/sqlite"
)

// Without this test, a copy stayed on the disk every night, until the disk was full. See docs/reviews.
func TestTheCopyLeavesNothingBehind(t *testing.T) {
	folder, temporary := t.TempDir(), t.TempDir()
	t.Setenv("TMPDIR", temporary)
	database := filepath.Join(folder, "live.db")
	notes, err := sqlite.Open(database, time.Now)
	if err != nil {
		t.Fatal(err)
	}
	notes.Close()
	var copied bytes.Buffer
	if err := copyTo(&copied, database); err != nil {
		t.Fatal(err)
	}
	if !bytes.HasPrefix(copied.Bytes(), []byte("SQLite format 3")) {
		t.Errorf("no database: %d bytes", copied.Len())
	}
	for folder, want := range map[string]int{folder: 1, temporary: 0} {
		if files, _ := os.ReadDir(folder); len(files) != want {
			t.Errorf("%d files in %s, want %d", len(files), folder, want)
		}
	}
}
