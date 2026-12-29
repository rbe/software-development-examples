package folder

import (
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"

	"example.org/aimee/api"
	"example.org/aimee/index"
	"example.org/aimee/query"
)

var _ api.Notes = Notes{}

func TestSearch(t *testing.T) {
	notes := Notes{t.TempDir(), index.New()}
	notes.Index.Put("a.txt", "Holiday\n\nThe boat was late.\nThe terrace was full.\n")
	notes.Index.Put("b.txt", "Terrace\n\nterrace boards\n")
	notes.Index.Put("c.txt", "Bins")
	hits, err := notes.Search(query.Word{Text: "terrace"})
	if err != nil || len(hits) != 2 {
		t.Fatal(hits, err)
	}
	if hits[0].Source != "b.txt" || hits[1].Excerpt != "The terrace was full." {
		t.Errorf("got %+v", hits)
	}
}

func TestAdd(t *testing.T) {
	notes := Notes{t.TempDir(), index.New()}
	name, err := notes.Add("../../Ladder?", "In the shed.")
	if err != nil || !strings.HasSuffix(name, "-ladder.txt") || strings.Contains(name, "/") {
		t.Fatal(name, err)
	}
	data, err := os.ReadFile(filepath.Join(notes.Path, name))
	if string(data) != "../../Ladder?\n\nIn the shed.\n" || err != nil {
		t.Errorf("%q %v", data, err)
	}
	if note, err := notes.Get(name); note.Text != "In the shed." || err != nil {
		t.Errorf("%+v %v", note, err)
	}
	if _, err := notes.Get("other.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("a missing note: %v", err)
	}
	if name, err = notes.Add("?!", ""); !strings.HasSuffix(name, "-note.txt") || err != nil {
		t.Error(name, err)
	}
}

func TestAddAtTheSameTime(t *testing.T) {
	notes := Notes{t.TempDir(), index.New()}
	var group sync.WaitGroup
	for range 20 {
		group.Go(func() {
			if _, err := notes.Add("Wash the car", ""); err != nil {
				t.Error(err)
			}
		})
	}
	group.Wait()
	files, err := os.ReadDir(notes.Path)
	if err != nil || len(files) != 20 || notes.Index.Len() != 20 {
		t.Errorf("%d files, %d in the index, %v", len(files), notes.Index.Len(), err)
	}
}
