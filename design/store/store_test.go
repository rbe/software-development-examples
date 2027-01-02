package store

import (
	"errors"
	"fmt"
	"io/fs"
	"maps"
	"math/rand/v2"
	"os"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"sync"
	"testing"

	"example.org/aimee/document"
	"example.org/aimee/query"
)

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

// content returns a document that is ready for the store.
func content(name, text string) *document.Document {
	d := document.Start(name)
	d.Read(text)
	d.Index()
	return d
}

func put(t *testing.T, s *Store, name, text string) {
	t.Helper()
	d := content(name, text)
	if err := s.Put(d); err != nil || d.State() != document.Searchable {
		t.Fatal(d.State(), err)
	}
}

// found returns the names of the documents that match, sorted.
func found(t *testing.T, s *Store, node query.Node) []string {
	t.Helper()
	matches, err := s.Matches(node)
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, match := range matches.Found {
		names = append(names, match.Name)
	}
	slices.Sort(names)
	return names
}

func search(t *testing.T, s *Store, text string) []string {
	t.Helper()
	node, err := query.Parse(text)
	if err != nil {
		t.Fatal(err)
	}
	return found(t, s, node)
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

// query.Match looks at one note after the other, without a database. Both must agree.
func TestSameAnswersAsMatch(t *testing.T) {
	s := empty(t)
	for name, text := range texts {
		put(t, s, name, text)
	}
	for range 1000 {
		node := randomQuery(4)
		var want []string
		for name, text := range texts {
			if query.Match(node, query.NewNote(query.DateOf(name), text)) {
				want = append(want, name)
			}
		}
		slices.Sort(want)
		if got := found(t, s, node); !slices.Equal(got, want) {
			t.Fatalf("%s: got %v, want %v", node, got, want)
		}
	}
}

func TestNumbersForTheOrder(t *testing.T) {
	s := empty(t)
	put(t, s, "a.txt", "Old ladder\n\nold paint")
	put(t, s, "b.txt", "Ladder")
	put(t, s, "c.txt", "Chairs")
	matches, err := s.Matches(query.And{Left: query.Word{Text: "old"}, Right: query.Word{Text: "ladder"}})
	if err != nil || len(matches.Found) != 1 {
		t.Fatal(matches, err)
	}
	want := map[string]float64{"old": 0.5, "ladder": 0.25}
	if got := matches.Found[0].Shares; !maps.Equal(got, want) {
		t.Errorf("shares: %v", got)
	}
	if matches.Documents != 3 || !maps.Equal(matches.With, map[string]int{"old": 1, "ladder": 2}) {
		t.Errorf("%d documents, %v", matches.Documents, matches.With)
	}
}

// A search never sees a document that has skipped a step, and a refused one says why.
func TestPutTakesOnlyIndexedDocuments(t *testing.T) {
	s := empty(t)
	d := document.Start("a.txt")
	d.Read("Ladder")
	func() {
		defer func() {
			if recover() == nil {
				t.Error("a document that is only read was stored")
			}
		}()
		s.Put(d)
	}()
	if number, err := s.Len(); number != 0 || err != nil {
		t.Errorf("%d documents, %v", number, err)
	}
}

func TestLongQueries(t *testing.T) {
	s := empty(t)
	put(t, s, "a.txt", "a")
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
		put(t, s, "a.txt", text)
	}
	if hits := search(t, s, "old"); len(hits) != 0 {
		t.Errorf("the old text is still found: %v", hits)
	}
	if note, err := s.Get("a.txt"); err != nil || note != (Note{Name: "a.txt", Title: "New", Text: "new words"}) {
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
	put(t, s, "a.txt", "Harmless")
	for _, input := range []string{"x' OR '1'='1", "x'; DROP TABLE documents; --"} {
		if names := found(t, s, query.Word{Text: input}); len(names) != 0 {
			t.Errorf("%s: %v", input, names)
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
	if hits := search(t, s, "car"); len(hits) != 5 || strings.Contains(hits[0], "/") {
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
	d := content(name, "Ladder\n\nIn the cellar.")
	if err := s.Put(d); !errors.Is(err, fs.ErrExist) || d.State() != document.Failed || d.Problem() != err {
		t.Errorf("Put: %v, and the document is %s", err, d.State())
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

func TestOpenSaysWhatIsWrong(t *testing.T) {
	path := filepath.Join(t.TempDir(), "letter.db")
	if err := os.WriteFile(path, []byte(strings.Repeat("Dear Sir or Madam, ", 100)), 0o600); err != nil {
		t.Fatal(err)
	}
	if _, err := Open(path); err == nil {
		t.Error("a letter was opened as a database")
	}
}
