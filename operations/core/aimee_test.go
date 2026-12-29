package core_test

import (
	"errors"
	"io/fs"
	"os/exec"
	"slices"
	"strings"
	"testing"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/store/memory"
)

const noor core.Owner = 1

func start() *core.Aimee {
	notes := memory.New()
	today := func() time.Time { return time.Date(2026, time.May, 14, 0, 0, 0, 0, time.UTC) }
	return core.New(core.Ways{"best": core.Best(notes)}, notes, today)
}

func read(name, content string) *document.Document {
	d := document.Start(name)
	d.Read(content)
	return d
}

func TestNoteIsNeverReplaced(t *testing.T) {
	aimee := start()
	for _, want := range []string{"2026-05-14-wash-the-car.txt", "2026-05-14-wash-the-car-2.txt"} {
		if name, err := aimee.Add(noor, "../Wash  the car", "Today."); name != want || err != nil {
			t.Errorf("got %s, %v, want %s", name, err, want)
		}
	}
}

func TestRules(t *testing.T) {
	aimee := start()
	for _, note := range []struct{ title, text string }{{" ", "No title."}, {"Café", "Caf\xe9"}} {
		_, err := aimee.Add(noor, note.title, note.text)
		var refused core.Refused
		if !errors.As(err, &refused) {
			t.Errorf("%q: %v", note.title, err)
		}
	}
}

func TestABrokenFileTakesItsOldVersionAway(t *testing.T) {
	aimee := start()
	d := read("a.txt", "Ladder\n\nIn the shed.")
	if err := aimee.Take(noor, d); err != nil || d.State() != document.Searchable {
		t.Fatal(d.State(), err)
	}
	if err := aimee.Take(noor, read("a.txt", "Caf\xe9")); err == nil {
		t.Error("nobody hears of the broken file")
	}
	if _, err := aimee.Get(noor, "a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("the old version is still there: %v", err)
	}
}

func TestAFileDoesNotReplaceANoteWithoutFile(t *testing.T) {
	aimee := start()
	name, err := aimee.Add(noor, "Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	d := read(name, "Ladder\n\nIn the cellar.")
	if err := aimee.Take(noor, d); !errors.Is(err, fs.ErrExist) || d.State() != document.Failed {
		t.Errorf("Take: %v, and the document is %s", err, d.State())
	}
}

func TestRemoveAndRestore(t *testing.T) {
	aimee := start()
	name, _ := aimee.Add(noor, "Ladder", "In the shed.")
	note, err := aimee.Remove(noor, name)
	if err != nil {
		t.Fatal(err)
	}
	if hits, _ := aimee.Search(t.Context(), noor, "", "ladder"); len(hits) != 0 {
		t.Errorf("a removed note is found: %v", hits)
	}
	if err := aimee.Restore(noor, note); err != nil {
		t.Error(err)
	}
	if back, err := aimee.Get(noor, name); back != note || err != nil {
		t.Errorf("%+v %v", back, err)
	}
	if err := aimee.Restore(noor, note); !errors.Is(err, fs.ErrExist) {
		t.Errorf("Restore although the name is taken: %v", err)
	}
}

// Of our own packages, the core may use document and query. Libraries, networks, pages and databases are taboo.
func TestTheCoreKnowsNothingOutside(t *testing.T) {
	list, err := exec.Command("go", "list", "-deps", "example.org/aimee/core").Output()
	if err != nil {
		t.Fatal(err)
	}
	const own = "example.org/aimee/"
	inside := []string{own + "core", own + "document", own + "query"}
	taboo := []string{"net", "net/http", "html/template", "encoding/json",
		"database/sql"}
	for _, name := range strings.Fields(string(list)) {
		first, _, _ := strings.Cut(name, "/")
		library := strings.Contains(first, ".") // such as modernc.org or example.org
		if library && !slices.Contains(inside, name) || slices.Contains(taboo, name) {
			t.Errorf("the core knows %s", name)
		}
	}
}
