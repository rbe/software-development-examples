package wire

import (
	"errors"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"

	"example.org/aimee/sync"
	"example.org/aimee/sync/folder"
)

const key = "a key for the tests only"

func device(t *testing.T, name string) (string, *sync.Replica) {
	t.Helper()
	path := t.TempDir()
	f, err := folder.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { f.Close() })
	r, err := sync.Open(name, f, f)
	if err != nil {
		t.Fatal(err)
	}
	return path, r
}

func TestOverHTTP(t *testing.T) {
	workshop, l := device(t, "workshop")
	train, p := device(t, "train")
	const name = "2026-06-11 café 100%.txt"
	os.WriteFile(filepath.Join(workshop, name), []byte("On the roof."), 0o600)
	os.WriteFile(filepath.Join(train, "b.txt"), []byte("two"), 0o600)
	var arrived []sync.Outcome
	server := httptest.NewServer(New(l, key, func(_ sync.Change, outcome sync.Outcome) { arrived = append(arrived, outcome) }))
	defer server.Close()
	client, err := NewClient(server.URL, key)
	if err != nil {
		t.Fatal(err)
	}
	if report, err := p.Exchange(t.Context(), client); report.Fetched != 1 || report.Delivered != 1 || err != nil {
		t.Errorf("%v %v", report, err)
	}
	if text, err := os.ReadFile(filepath.Join(train, name)); string(text) != "On the roof." {
		t.Errorf("%q %v", text, err)
	}
	if len(arrived) != 1 || arrived[0] != sync.Taken {
		t.Error(arrived)
	}
	stranger, _ := NewClient(server.URL, "another key, also long")
	if _, err := stranger.States(t.Context()); !errors.Is(err, sync.ErrRefused) {
		t.Errorf("a wrong key: %v", err)
	}
	if _, err := client.Deliver(t.Context(), sync.Change{Name: "../../x.txt"}); err == nil {
		t.Error("a way out of the folder was accepted")
	}
}

func TestTheKeyIsNotSentInTheOpen(t *testing.T) {
	for address, ok := range map[string]bool{"https://workshop.example": true, "http://127.0.0.1:8070": true,
		"http://workshop.example": false, "http://127.0.0.1.example": false, "workshop": false} {
		if _, err := NewClient(address, key); (err == nil) != ok {
			t.Errorf("%s: %v", address, err)
		}
	}
}

var _ http.Handler = New(nil, key, nil)
