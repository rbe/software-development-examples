package sqlite

import (
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/login"
)

func allNames(t *testing.T, s *Store) []string {
	t.Helper()
	rows, err := s.db.Query("SELECT name FROM documents ORDER BY name")
	if err != nil {
		t.Fatal(err)
	}
	defer rows.Close()
	var all []string
	for rows.Next() {
		var name string
		rows.Scan(&name)
		all = append(all, name)
	}
	return all
}

func TestADeletedNoteDoesNotComeBackWithACopy(t *testing.T) {
	folder := t.TempDir()
	s := open(t, filepath.Join(folder, "live.db"))
	if err := s.SetUser("noor", "correct horse battery staple"); err != nil {
		t.Fatal(err)
	}
	noor, err := s.UserByPassword("noor", "correct horse battery staple")
	if err != nil {
		t.Fatal(err)
	}
	aimee := core.New(nil, s, time.Now)
	for _, note := range []core.Note{{Name: "keep.txt", Title: "Keep", Text: "Ladder"}, {Name: "gone.txt", Title: "Gone", Text: "Told me in confidence"}} {
		if err := aimee.Restore(core.Owner(noor.ID), note); err != nil {
			t.Fatal(err)
		}
	}
	token, err := s.NewToken(login.Session, noor, time.Hour)
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(folder, "copy.db")
	if err := s.CopyTo(path); err != nil {
		t.Fatal(err)
	}
	if _, err := s.Remove(core.Owner(noor.ID), "gone.txt"); err != nil {
		t.Fatal(err)
	}
	deleted, err := s.Deleted()
	if err != nil || len(deleted) != 1 || len(deleted[0]) != 32 {
		t.Fatalf("%v %v", deleted, err)
	}

	copied := open(t, path)
	if got := allNames(t, copied); !slices.Equal(got, []string{"gone.txt", "keep.txt"}) {
		t.Fatalf("the copy has %v", got) // otherwise the rest would prove nothing
	}
	if gone, err := copied.Forget(deleted); gone != 1 || err != nil {
		t.Errorf("%d %v", gone, err)
	}
	if got := allNames(t, copied); !slices.Equal(got, []string{"keep.txt"}) {
		t.Errorf("after Forget: %v", got)
	}
	if _, err := copied.UserByToken(login.Session, token); err == nil {
		t.Error("an old login still opens the copy")
	}
	if again, _ := copied.Deleted(); !slices.Equal(again, deleted) {
		t.Errorf("the copy has forgotten what was deleted: %v", again)
	}
	copied.Close()
	bytes, err := os.ReadFile(path)
	if err != nil || strings.Contains(string(bytes), "confidence") {
		t.Errorf("the text is still in the file, %v", err)
	}
}

func TestEveryWayOfDeletingIsRemembered(t *testing.T) {
	s := open(t, filepath.Join(t.TempDir(), "live.db"))
	aimee := core.New(nil, s, time.Now)
	s.SetUser("noor", "correct horse battery staple")
	s.SetUser("ben", "correct horse battery staple")
	for i, forget := range []func(){
		func() { s.Remove(1, "a.txt") },
		func() { s.Delete(1, "a.txt") },
		func() { s.db.Exec("DELETE FROM users WHERE id = 1") }, // the notes go with their owner
	} {
		if err := aimee.Restore(1, core.Note{Name: "a.txt", Title: "A"}); err != nil {
			t.Fatal(err)
		}
		forget()
		if deleted, _ := s.Deleted(); len(deleted) != i+1 {
			t.Errorf("way %d: %d are remembered", i, len(deleted))
		}
	}
}

func TestADamagedCopyIsRefused(t *testing.T) {
	path := filepath.Join(t.TempDir(), "copy.db")
	s := open(t, path)
	s.SetUser("noor", "correct horse battery staple")
	aimee := core.New(nil, s, time.Now)
	for _, name := range []string{"a.txt", "b.txt", "c.txt"} {
		if err := aimee.Restore(1, core.Note{Name: name, Title: name, Text: strings.Repeat(name+" ", 3000)}); err != nil {
			t.Fatal(err)
		}
	}
	s.Close()
	bytes, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	for i := len(bytes) / 2; i < len(bytes); i++ {
		bytes[i] = 0xff
	}
	os.WriteFile(path, bytes, 0o600)
	damaged, err := Open(path, time.Now)
	if err != nil {
		return // refused even earlier
	}
	defer damaged.Close()
	if _, err := damaged.Forget(nil); err == nil {
		t.Error("nobody noticed the damage")
	}
}
