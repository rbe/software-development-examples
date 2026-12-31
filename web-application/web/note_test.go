package web

import (
	"io"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"strings"
	"testing"

	"example.org/aimee/store"
)

// start runs the pages with an empty database of their own.
func start(t *testing.T) (address string, notes *store.Store) {
	notes, err := store.Open(filepath.Join(t.TempDir(), "test.db"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { notes.Close() })
	aimee := httptest.NewUnstartedServer(nil)
	aimee.Config.Handler = New(notes, aimee.Listener.Addr().String())
	aimee.Start()
	t.Cleanup(aimee.Close)
	return "http://" + aimee.Listener.Addr().String(), notes
}

// want compares the status of an answer, and looks for a text in its body.
func want(t *testing.T, what string, answer *http.Response, err error, status int, text string) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
	defer answer.Body.Close()
	body, err := io.ReadAll(answer.Body)
	if err != nil {
		t.Fatal(err)
	}
	if answer.StatusCode != status || !strings.Contains(string(body), text) {
		t.Errorf("%s: got %d %.300s, want %d with %q", what, answer.StatusCode, body, status, text)
	}
}

func TestNote(t *testing.T) {
	address, notes := start(t)
	name, err := notes.Add("Ladder & rope", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	answer, err := http.Get(address + "/note/" + name)
	want(t, "the title", answer, err, 200, "<h1>Ladder &amp; rope</h1>")
	answer, err = http.Get(address + "/note/" + name)
	want(t, "the text", answer, err, 200, "In the shed.")
	answer, err = http.Get(address + "/note/nothing.txt")
	want(t, "a note that is not there", answer, err, 404, "There is no note with this name.")
	answer, err = http.Get(address + "/search?q=ladder")
	want(t, "the interface still answers", answer, err, 200, `"hits"`)
}
