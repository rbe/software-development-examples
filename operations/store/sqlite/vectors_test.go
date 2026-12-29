package sqlite

import (
	"bytes"
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/meaning/standin"
)

func learn(t *testing.T, s *Store, model *standin.Model, want int) {
	t.Helper()
	if number, err := core.Learn(t.Context(), model, s); number != want || err != nil {
		t.Fatalf("learned %d, %v, want %d", number, err, want)
	}
}

func byMeaning(t *testing.T, s *Store, model *standin.Model, owner core.Owner, question string) []string {
	t.Helper()
	hits, err := core.Meaning(model, s)(t.Context(), owner, question)
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, hit := range hits {
		names = append(names, hit.Source)
	}
	return names
}

// count returns the number of rows in a table.
func count(t *testing.T, s *Store, table string) int {
	t.Helper()
	var number int
	if err := s.db.QueryRow("SELECT count(*) FROM " + table).Scan(&number); err != nil {
		t.Fatal(err)
	}
	return number
}

func TestMeaning(t *testing.T) {
	s, model := empty(t), &standin.Model{Name: "one"}
	put(t, s, "garden.txt", "Beer garden\n\nUnder the chestnut.")
	put(t, s, "key.txt", "Spare key\n\nWith the neighbors.")
	learn(t, s, model, 2)
	learn(t, s, model, 0) // nothing new
	if got := byMeaning(t, s, model, noor, "outside"); !slices.Equal(got, []string{"garden.txt", "key.txt"}) {
		t.Errorf("got %v", got)
	}
	// Vectors of another model say nothing, so every note is learned again.
	other := &standin.Model{Name: "two"}
	if got := byMeaning(t, s, other, noor, "outside"); got != nil {
		t.Errorf("another model finds %v", got)
	}
	learn(t, s, other, 2)
	if number := count(t, s, "vectors"); number != 2 {
		t.Errorf("%d vectors, the old ones are still there", number)
	}
}

func TestNobodyFindsSomebodyElsesNoteByMeaning(t *testing.T) {
	s, model := empty(t), &standin.Model{Name: "one"}
	put(t, s, "garden.txt", "Beer garden")
	for _, name := range []string{"terrace.txt", "soup.txt"} {
		d := document.Start(name)
		d.Read("Secret " + name[:len(name)-4])
		d.Index()
		if err := s.Insert(ben, d); err != nil {
			t.Fatal(err)
		}
	}
	learn(t, s, model, 3)
	if got := byMeaning(t, s, model, noor, "outside"); !slices.Equal(got, []string{"garden.txt"}) {
		t.Errorf("noor finds %v", got)
	}
	for name, want := range map[string]int{"terrace.txt": 0, "garden.txt": 0} {
		if near, err := s.Similar(noor, name, 3); len(near) != want || err != nil {
			t.Errorf("similar to %s: %v, %v", name, near, err)
		}
	}
	if near, err := s.Similar(ben, "terrace.txt", 3); len(near) != 1 || near[0].Name != "soup.txt" || err != nil {
		t.Errorf("ben: %v, %v", near, err) // the counter-check
	}
}

func TestAChangedNoteLosesItsOldVectors(t *testing.T) {
	s, model := empty(t), &standin.Model{Name: "one"}
	put(t, s, "a.txt", "Beer garden")
	learn(t, s, model, 1)
	put(t, s, "a.txt", "Pumpkin soup")
	if number := count(t, s, "vectors"); number != 0 {
		t.Errorf("%d vectors of the old text", number)
	}
	learn(t, s, model, 1)
}

// The model calculates while somebody deletes the note, or writes another one under its name.
func TestADeletedNoteDoesNotComeBack(t *testing.T) {
	for what, during := range map[string]func(*Store){
		"deleted": func(s *Store) { s.Delete(noor, "a.txt") },
		"changed": func(s *Store) { put(t, s, "a.txt", "Pumpkin soup") },
	} {
		s := empty(t)
		put(t, s, "a.txt", "Beer garden")
		learn(t, s, &standin.Model{Name: "one", During: func() { during(s) }}, 0)
		if number := count(t, s, "vectors"); number != 0 {
			t.Errorf("%s: %d vectors are back", what, number)
		}
	}
}

func TestLearnedNeedsTheNote(t *testing.T) {
	err := empty(t).Learned(core.Owned{Owner: noor, Note: core.Note{Name: "a.txt"}}, "one", nil)
	if !errors.Is(err, fs.ErrNotExist) {
		t.Error(err)
	}
}

// After a deletion, neither the text nor the vector stands anywhere in the files of the database.
func TestNothingIsLeftInTheFiles(t *testing.T) {
	path := filepath.Join(t.TempDir(), "aimee.db")
	s := open(t, path)
	if _, err := s.db.Exec("INSERT INTO users (name, password) VALUES ('noor', '')"); err != nil {
		t.Fatal(err)
	}
	put(t, s, "2026-05-14-secret.txt", "Zanzibar\n\nUnder the chestnut, with Philomena.")
	model := &standin.Model{Name: "one"}
	learn(t, s, model, 1)
	var vector []byte
	if err := s.db.QueryRow("SELECT vector FROM vectors").Scan(&vector); err != nil {
		t.Fatal(err)
	}
	traces := map[string][]byte{"title": []byte("Zanzibar"), "word": []byte("philomena"), "name": []byte("2026-05-14-secret"), "vector": vector}
	left := func() (found []string) {
		files, err := filepath.Glob(path + "*")
		if err != nil {
			t.Fatal(err)
		}
		for _, file := range files {
			content, err := os.ReadFile(file)
			if err != nil {
				t.Fatal(err)
			}
			for what, trace := range traces {
				if bytes.Contains(content, trace) {
					found = append(found, what)
				}
			}
		}
		slices.Sort(found)
		return slices.Compact(found)
	}
	if got := left(); len(got) != len(traces) {
		t.Fatalf("this test sees only %v", got) // the counter-check
	}
	if err := s.Delete(noor, "2026-05-14-secret.txt"); err != nil {
		t.Fatal(err)
	}
	if got := left(); got != nil {
		t.Errorf("still there: %v", got)
	}
}
