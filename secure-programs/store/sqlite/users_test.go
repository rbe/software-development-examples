package sqlite

import (
	"errors"
	"io/fs"
	"path/filepath"
	"testing"
	"time"

	"example.org/aimee/login"
)

const secret = "correct horse battery staple"

func TestPasswordGetsAnAnswerAndNoHash(t *testing.T) {
	s := open(t, filepath.Join(t.TempDir(), "test.db"))
	if err := s.SetUser("noor", secret); err != nil {
		t.Fatal(err)
	}
	if user, err := s.UserByPassword("noor", secret); user != (login.User{ID: 1, Name: "noor"}) || err != nil {
		t.Errorf("%+v %v", user, err)
	}
	_, wrongPassword := s.UserByPassword("noor", "tulip")
	_, wrongName := s.UserByPassword("ben", secret)
	if !errors.Is(wrongPassword, fs.ErrNotExist) || wrongPassword.Error() != wrongName.Error() {
		t.Errorf("the answers differ: %v, %v", wrongPassword, wrongName)
	}
}

func TestClock(t *testing.T) {
	now := time.Date(2026, time.May, 14, 23, 59, 0, 0, time.UTC)
	s, err := Open(filepath.Join(t.TempDir(), "test.db"), func() time.Time { return now })
	if err != nil {
		t.Fatal(err)
	}
	defer s.Close()
	if err := s.SetUser("noor", secret); err != nil {
		t.Fatal(err)
	}
	noor, err := s.UserByPassword("noor", secret)
	if err != nil {
		t.Fatal(err)
	}
	token, err := s.NewToken(login.Session, noor, 7*24*time.Hour)
	if err != nil {
		t.Fatal(err)
	}
	now = now.Add(7*24*time.Hour - time.Second)
	if user, err := s.UserByToken(login.Session, token); user.Name != "noor" || err != nil {
		t.Errorf("a second before the end: %v %v", user, err)
	}
	now = now.Add(time.Second)
	if _, err := s.UserByToken(login.Session, token); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("at the end: %v", err)
	}
}
