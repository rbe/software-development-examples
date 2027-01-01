package sqlite

import (
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"testing"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/store/storetest"
)

func TestContract(t *testing.T) {
	storetest.Test(t, func(t *testing.T) core.Notes { return empty(t) })
}

func open(t *testing.T, path string) *Store {
	t.Helper()
	s, err := Open(path, time.Now)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { s.Close() })
	return s
}

// The first users in the database.
const (
	noor core.Owner = 1
	ben  core.Owner = 2
)

func empty(t *testing.T) *Store {
	t.Helper()
	name := "a b?ü#%.db"
	if runtime.GOOS == "windows" {
		name = "a bü#%.db" // no file there may have a question mark in its name
	}
	s := open(t, filepath.Join(t.TempDir(), name))
	if _, err := s.db.Exec("INSERT INTO users (name, password) VALUES ('noor', ''), ('ben', '')"); err != nil {
		t.Fatal(err)
	}
	return s
}

func TestLongQueries(t *testing.T) {
	s := empty(t)
	put(t, s, "a.txt", "a")
	for _, text := range []string{
		strings.Repeat("a ", 500), strings.Repeat("not ", 248) + "a", strings.Repeat("a (", 249) + "a" + strings.Repeat(")", 249),
	} {
		if hits := names(t, s, text); len(hits) != 1 {
			t.Errorf("%.20s...: %d hits", text, len(hits))
		}
	}
}

// The names of the documents that match.
func names(t *testing.T, s *Store, text string) []string {
	t.Helper()
	node, err := query.Parse(text)
	if err != nil {
		t.Fatal(err)
	}
	return matching(t, s, node)
}

func matching(t *testing.T, s *Store, node query.Node) []string {
	t.Helper()
	matches, err := s.Matches(noor, node)
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, match := range matches.Found {
		names = append(names, match.Name)
	}
	return names
}

func put(t *testing.T, s *Store, name, text string) {
	t.Helper()
	d := document.Start(name)
	d.Read(text)
	d.Index()
	if err := s.Put(noor, d); err != nil {
		t.Fatal(err)
	}
}

func TestDeleteLeavesNoWords(t *testing.T) {
	s := empty(t)
	put(t, s, "a.txt", "Ladder")
	if err := s.Delete(noor, "a.txt"); err != nil {
		t.Fatal(err)
	}
	var words int
	if err := s.db.QueryRow("SELECT count(*) FROM words").Scan(&words); err != nil || words != 0 {
		t.Errorf("%d words are left, %v", words, err)
	}
}

func TestFilesAreOnlyThoseFromTheFolder(t *testing.T) {
	s := empty(t)
	put(t, s, "a.txt", "Ladder")
	d := document.Start("b.txt")
	d.Read("Chairs")
	d.Index()
	if err := s.Insert(noor, d); err != nil {
		t.Fatal(err)
	}
	if files, err := s.Files(); !slices.Equal(files, []string{"a.txt"}) || err != nil {
		t.Errorf("files: %v %v", files, err)
	}
}

func TestAnInjectionIsOnlyAStrangeWord(t *testing.T) {
	s := empty(t)
	put(t, s, "a.txt", "Harmless")
	for _, input := range []string{"x' OR '1'='1", "x'; DROP TABLE documents; --"} {
		if names := matching(t, s, query.Word{Text: input}); len(names) != 0 {
			t.Errorf("%s: %v", input, names)
		}
	}
	if number, err := s.Len(); number != 1 || err != nil {
		t.Errorf("%d documents, %v", number, err)
	}
}

// A database of version 1, with a note in it, must survive the way to the newest version.
func TestMigrationsKeepTheData(t *testing.T) {
	path := filepath.Join(t.TempDir(), "old.db")
	all := migrations
	t.Cleanup(func() { migrations = all })

	migrations = all[:1]
	old, err := Open(path, time.Now)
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
	if _, err := Open(path, time.Now); err == nil {
		t.Error("an older program opened a newer database")
	}
}

func TestAFailedMigrationLeavesNothing(t *testing.T) {
	path := filepath.Join(t.TempDir(), "a.db")
	open(t, path).Close()
	all := migrations
	t.Cleanup(func() { migrations = all })
	migrations = append(slices.Clone(all), "CREATE TABLE half (a); INSERT INTO nowhere VALUES (1);")
	if _, err := Open(path, time.Now); err == nil {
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
	if _, err := Open(path, time.Now); err == nil {
		t.Error("a letter was opened as a database")
	}
}

// Notes from the time before owners belong to nobody until the folder has an owner.
func TestOldNotesGetAnOwner(t *testing.T) {
	path := filepath.Join(t.TempDir(), "old.db")
	all := migrations
	t.Cleanup(func() { migrations = all })
	migrations = all[:3]
	old, err := Open(path, time.Now)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := old.db.Exec(`INSERT INTO users (name, password) VALUES ('noor', ''), ('ben', '');
		INSERT INTO documents (id, name, title, text, origin) VALUES (7, 'a.txt', 'Ladder', 'Shed', 'network');
		INSERT INTO words VALUES ('ladder', 7, 1), ('shed', 7, 1)`); err != nil {
		t.Fatal(err)
	}
	old.Close()

	migrations = all
	s := open(t, path)
	for _, owner := range []core.Owner{0, noor, ben} {
		if _, err := s.Get(owner, "a.txt"); !errors.Is(err, fs.ErrNotExist) {
			t.Errorf("owner %d sees a note without an owner: %v", owner, err)
		}
	}
	if err := s.GiveFolder(noor); err != nil {
		t.Fatal(err)
	}
	if hits := names(t, s, "shed"); !slices.Equal(hits, []string{"a.txt"}) {
		t.Errorf("noor finds %v", hits)
	}
	if _, err := s.Get(ben, "a.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("ben: %v", err)
	}
}

func TestAnotherOwnerOfTheFolder(t *testing.T) {
	s := empty(t)
	put(t, s, "file.txt", "Ladder")
	d := document.Start("own.txt")
	d.Read("Chairs")
	d.Index()
	if err := errors.Join(s.Insert(noor, d), s.GiveFolder(ben)); err != nil {
		t.Fatal(err)
	}
	if _, err := s.Get(noor, "file.txt"); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("noor keeps a file of ben: %v", err)
	}
	if _, err := s.Get(noor, "own.txt"); err != nil {
		t.Errorf("noor loses a note without a file: %v", err)
	}
}

func TestOnlyTheOwnAccountReadsTheDatabase(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("Windows has no such rights in the mode of a file")
	}
	path := filepath.Join(t.TempDir(), "open.db")
	if err := os.WriteFile(path, nil, 0o644); err != nil { // from an older version
		t.Fatal(err)
	}
	open(t, path)
	for _, name := range []string{path, path + "-wal", path + "-shm"} {
		info, err := os.Stat(name)
		if err != nil {
			t.Fatal(err)
		}
		if info.Mode().Perm() != 0o600 {
			t.Errorf("%s: %v", filepath.Base(name), info.Mode())
		}
	}
}
