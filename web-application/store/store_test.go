package store

import (
	"errors"
	"fmt"
	"io/fs"
	"math"
	"math/rand/v2"
	"os"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"sync"
	"testing"

	"example.org/aimee/api"
	"example.org/aimee/index"
	"example.org/aimee/query"
)

var _ api.Notes = (*Store)(nil)

func open(t *testing.T, path string) *Store {
	t.Helper()
	s, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { s.Close() })
	return s
}

func empty(t *testing.T) *Store {
	t.Helper()
	name := "a b?ü#%.db"
	if runtime.GOOS == "windows" {
		name = "a bü#%.db" // no file there may have a question mark in its name
	}
	return open(t, filepath.Join(t.TempDir(), name))
}

func search(t *testing.T, s *Store, text string) []api.Hit {
	t.Helper()
	node, err := query.Parse(text)
	if err != nil {
		t.Fatal(err)
	}
	hits, err := s.Search(node)
	if err != nil {
		t.Fatal(err)
	}
	return hits
}

var texts = map[string]string{
	"2026-01-25-winter.txt": "The terrace in winter\n\nIt is glazed.",
	"2026-05-14-garden.txt": "Beer garden\n\nThe terrace is by the river. The river is loud.",
	"2026-05-23-boards.txt": "Terrace boards\n\nNew boards for the terrace.",
	"river.txt":             "The river\n\nNobody knows when.",
	"plants.md":             "Plants for a garden in winter",
}

// randomQuery builds a tree with at most depth levels below its root.
func randomQuery(depth int) query.Node {
	words := []string{"terrace", "the", "winter", "garden", "river", "is", "nowhere"}
	kind := rand.IntN(7)
	if depth == 0 {
		kind = rand.IntN(4)
	}
	switch kind {
	case 0, 1:
		return query.Word{Text: words[rand.IntN(len(words))]}
	case 2:
		return query.Since{Date: fmt.Sprintf("2026-%02d", 1+rand.IntN(6))}
	case 3:
		return query.Before{Date: fmt.Sprintf("2026-%02d-14", 1+rand.IntN(6))}
	case 4:
		return query.Not{Inner: randomQuery(depth - 1)}
	case 5:
		return query.And{Left: randomQuery(depth - 1), Right: randomQuery(depth - 1)}
	}
	return query.Or{Left: randomQuery(depth - 1), Right: randomQuery(depth - 1)}
}

func agree(hits []api.Hit, found []index.Found) bool {
	return slices.EqualFunc(hits, found, func(a api.Hit, b index.Found) bool {
		return a.Source == b.Name && math.Abs(a.Score-b.Score) < 1e-4
	})
}

// The index in memory answers the same queries in another way. Both must agree.
func TestSameAnswersAsTheIndex(t *testing.T) {
	s, twin := empty(t), index.New()
	for name, text := range texts {
		if err := s.Put(name, text); err != nil {
			t.Fatal(err)
		}
		twin.Put(name, text)
	}
	for range 1000 {
		node := randomQuery(4)
		hits, err := s.Search(node)
		if err != nil {
			t.Fatal(err)
		}
		if !agree(hits, twin.Rank(node)) {
			t.Fatalf("%s: the database says %v, the index says %v", node, hits, twin.Rank(node))
		}
	}
}

func TestLongQueries(t *testing.T) {
	s := empty(t)
	if err := s.Put("a.txt", "a"); err != nil {
		t.Fatal(err)
	}
	for _, text := range []string{
		strings.Repeat("a ", 500), strings.Repeat("not ", 248) + "a", strings.Repeat("a (", 249) + "a" + strings.Repeat(")", 249),
	} {
		if hits := search(t, s, text); len(hits) != 1 {
			t.Errorf("%.20s...: %d hits", text, len(hits))
		}
	}
}

func TestReplaceAndDelete(t *testing.T) {
	s := empty(t)
	for _, text := range []string{"Old\n\nold words", "New\n\nnew words"} {
		if err := s.Put("a.txt", text); err != nil {
			t.Fatal(err)
		}
	}
	if hits := search(t, s, "old"); len(hits) != 0 {
		t.Errorf("the old text is still found: %v", hits)
	}
	if note, err := s.Get("a.txt"); err != nil || note != (api.Note{Name: "a.txt", Title: "New", Text: "new words"}) {
		t.Errorf("%+v %v", note, err)
	}
	if err := errors.Join(s.Delete("a.txt"), s.Delete("a.txt")); err != nil {
		t.Error(err)
	}
	if _, err := s.Get("a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("after Delete: %v", err)
	}
	var words int
	if err := s.db.QueryRow("SELECT count(*) FROM words").Scan(&words); err != nil || words != 0 {
		t.Errorf("%d words are left, %v", words, err)
	}
}

func TestAnInjectionIsOnlyAStrangeWord(t *testing.T) {
	s := empty(t)
	if err := s.Put("a.txt", "Harmless"); err != nil {
		t.Fatal(err)
	}
	for _, input := range []string{"x' OR '1'='1", "x'; DROP TABLE documents; --"} {
		hits, err := s.Search(query.Word{Text: input})
		if err != nil || len(hits) != 0 {
			t.Errorf("%s: %v %v", input, hits, err)
		}
	}
	if number, err := s.Len(); number != 1 || err != nil {
		t.Errorf("%d documents, %v", number, err)
	}
}

func TestAddAtTheSameTime(t *testing.T) {
	s := empty(t)
	var group sync.WaitGroup
	for range 5 { // all want the same name, so the fifth may need five attempts
		group.Go(func() {
			if _, err := s.Add("../Wash the car", "Today."); err != nil {
				t.Error(err)
			}
			search(t, s, "car")
		})
	}
	group.Wait()
	if hits := search(t, s, "car"); len(hits) != 5 || strings.Contains(hits[0].Source, "/") {
		t.Errorf("%d notes: %v", len(hits), hits)
	}
	if files, err := s.Files(); len(files) != 0 || err != nil {
		t.Errorf("files: %v %v", files, err)
	}
}

func TestAFileDoesNotReplaceANoteWithoutFile(t *testing.T) {
	s := empty(t)
	name, err := s.Add("Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	if err := s.Put(name, "Ladder\n\nIn the cellar."); !errors.Is(err, fs.ErrExist) {
		t.Errorf("Put: %v", err)
	}
	if note, err := s.Get(name); note.Text != "In the shed." || err != nil {
		t.Errorf("%+v %v", note, err)
	}
}

// A database of version 1, with a note in it, must survive the way to the newest version.
func TestMigrationsKeepTheData(t *testing.T) {
	path := filepath.Join(t.TempDir(), "old.db")
	all := migrations
	t.Cleanup(func() { migrations = all })

	migrations = all[:1]
	old, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := old.db.Exec("INSERT INTO documents (name, title, text) VALUES ('a.txt', 'Ladder', 'Shed')"); err != nil {
		t.Fatal(err)
	}
	old.Close()

	migrations = all
	s := open(t, path)
	if files, err := s.Files(); !slices.Equal(files, []string{"a.txt"}) || err != nil {
		t.Errorf("files: %v %v", files, err)
	}

	migrations = all[:1]
	if _, err := Open(path); err == nil {
		t.Error("an older program opened a newer database")
	}
}

func TestAFailedMigrationLeavesNothing(t *testing.T) {
	path := filepath.Join(t.TempDir(), "a.db")
	open(t, path).Close()
	all := migrations
	t.Cleanup(func() { migrations = all })
	migrations = append(slices.Clone(all), "CREATE TABLE half (a); INSERT INTO nowhere VALUES (1);")
	if _, err := Open(path); err == nil {
		t.Fatal("the wrong step went through")
	}
	migrations = all
	s := open(t, path)
	var tables int
	if err := s.db.QueryRow("SELECT count(*) FROM sqlite_schema WHERE name = 'half'").Scan(&tables); err != nil || tables != 0 {
		t.Errorf("%d tables named half, %v", tables, err)
	}
}

func TestExcerpt(t *testing.T) {
	s := empty(t)
	if err := s.Put("a.txt", "Holiday\n\nThe boat was late.\nThe terrace was full.\n"); err != nil {
		t.Fatal(err)
	}
	if hits := search(t, s, "terrace"); len(hits) != 1 || hits[0].Excerpt != "The terrace was full." {
		t.Errorf("%+v", hits)
	}
}

func TestOpenSaysWhatIsWrong(t *testing.T) {
	path := filepath.Join(t.TempDir(), "letter.db")
	if err := os.WriteFile(path, []byte(strings.Repeat("Dear Sir or Madam, ", 100)), 0o600); err != nil {
		t.Fatal(err)
	}
	if _, err := Open(path); err == nil {
		t.Error("a letter was opened as a database")
	}
}
