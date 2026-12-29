package main

import (
	"net/http"
	"net/http/httptest"
	"net/url"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"example.org/aimee/store/sqlite"
)

func TestHealth(t *testing.T) {
	notes, err := sqlite.Open(filepath.Join(t.TempDir(), "test.db"), time.Now)
	if err != nil {
		t.Fatal(err)
	}
	pages := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(http.StatusTeapot) })
	server := httptest.NewServer(withHealth(notes, pages))
	defer server.Close()
	ask := func(path string) (int, string) {
		answer, err := http.Get(server.URL + path)
		if err != nil {
			t.Fatal(err)
		}
		defer answer.Body.Close()
		text := new(strings.Builder)
		answer.Write(text)
		return answer.StatusCode, text.String()
	}
	address, _ := url.Parse(server.URL)

	if status, text := ask("/health"); status != 200 || !strings.Contains(text, `{"well":true,"version":"unknown"}`) {
		t.Errorf("%d %s", status, text)
	}
	if err := askHealth(address.Port()); err != nil {
		t.Error(err)
	}
	if status, _ := ask("/login"); status != http.StatusTeapot {
		t.Errorf("the pages do not get their request: %d", status)
	}

	notes.Close() // now the database gives no answer
	if status, text := ask("/health"); status != 503 || !strings.Contains(text, `"well":false`) {
		t.Errorf("without a database: %d %s", status, text)
	}
	if askHealth(address.Port()) == nil {
		t.Error("askHealth finds it well")
	}
}
