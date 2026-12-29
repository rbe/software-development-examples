package sqlite

import (
	"errors"
	"io/fs"
	"path/filepath"
	"testing"
	"time"

	"example.org/aimee/store"
)

func TestClock(t *testing.T) {
	now := time.Date(2026, time.May, 14, 23, 59, 0, 0, time.UTC)
	s, err := Open(filepath.Join(t.TempDir(), "test.db"), func() time.Time { return now })
	if err != nil {
		t.Fatal(err)
	}
	defer s.Close()
	if name, err := s.Add("Ladder", ""); name != "2026-05-14-ladder.txt" || err != nil {
		t.Errorf("%s %v", name, err)
	}

	if err := s.SetUser("noor", "a hash"); err != nil {
		t.Fatal(err)
	}
	noor, _ := s.User("noor")
	token, err := s.NewToken(store.Session, noor, 7*24*time.Hour)
	if err != nil {
		t.Fatal(err)
	}
	now = now.Add(7*24*time.Hour - time.Second)
	if user, err := s.UserByToken(store.Session, token); user.Name != "noor" || err != nil {
		t.Errorf("a second before the end: %v %v", user, err)
	}
	now = now.Add(time.Second)
	if _, err := s.UserByToken(store.Session, token); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("at the end: %v", err)
	}
}
