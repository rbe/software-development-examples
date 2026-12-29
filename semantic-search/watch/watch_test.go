package watch

import (
	"context"
	"os"
	"path/filepath"
	"slices"
	"testing"
	"time"
)

func TestCompare(t *testing.T) {
	old := State{"a.txt": {10, 1}, "b.txt": {10, 1}, "c.txt": {10, 1}, "d.txt": {10, 1}}
	now := State{"a.txt": {10, 1}, "b.txt": {11, 1}, "c.txt": {10, 2}, "e.txt": {10, 1}}
	want := []Change{{"changed", "b.txt"}, {"changed", "c.txt"}, {"deleted", "d.txt"}, {"new", "e.txt"}}
	if got := Compare(old, now); !slices.Equal(got, want) {
		t.Errorf("got %v, want %v", got, want)
	}
	if got := Compare(now, now); len(got) != 0 {
		t.Errorf("nothing changed, but got %v", got)
	}
}

func TestLookTakesOnlyNotes(t *testing.T) {
	folder := t.TempDir()
	for _, name := range []string{"a.txt", "b.md", "c.txt.tmp", "questions.tsv"} {
		write(t, folder, name, "x")
	}
	state, err := Look(folder)
	if err != nil {
		t.Fatal(err)
	}
	if len(state) != 2 || state["a.txt"].Size != 1 {
		t.Errorf("got %v", state)
	}
	if _, err := Look(filepath.Join(folder, "missing")); err == nil {
		t.Error("a missing folder gave no error")
	}
}

func TestFolderReportsAndStops(t *testing.T) {
	folder := t.TempDir()
	write(t, folder, "a.txt", "x")
	ctx, stop := context.WithTimeout(context.Background(), 10*time.Second)
	defer stop()
	var got []Change
	err := Folder(ctx, folder, time.Millisecond, nil, func(change Change) {
		got = append(got, change)
		stop()
	})
	if err != nil {
		t.Fatal(err)
	}
	if want := []Change{{"new", "a.txt"}}; !slices.Equal(got, want) {
		t.Errorf("got %v, want %v", got, want)
	}
}

func write(t *testing.T, folder, name, text string) {
	t.Helper()
	if err := os.WriteFile(filepath.Join(folder, name), []byte(text), 0o600); err != nil {
		t.Fatal(err)
	}
}
