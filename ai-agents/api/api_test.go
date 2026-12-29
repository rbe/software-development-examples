package api

import (
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/store/memory"
)

const noor core.Owner = 1

// broken fails when somebody searches for "broken". Otherwise it is a normal place for notes.
type broken struct{ *memory.Store }

func (b broken) Matches(owner core.Owner, node query.Node) (core.Matches, error) {
	if node.String() == "broken" {
		return core.Matches{}, errors.New("secret detail")
	}
	return b.Store.Matches(owner, node)
}

// start puts the interface in front of a core with two notes from the folder.
func start(t *testing.T) http.Handler {
	t.Helper()
	notes := broken{memory.New()}
	today := func() time.Time { return time.Date(2026, time.May, 14, 0, 0, 0, 0, time.UTC) }
	aimee := core.New(core.Ways{"best": core.Best(notes)}, notes, today)
	for name, content := range map[string]string{"a.txt": "Shed\n\nThe ladder is new.", "b.txt": "Chairs"} {
		d := document.Start(name)
		d.Read(content)
		if err := aimee.Take(noor, d); err != nil {
			t.Fatal(err)
		}
	}
	return New(aimee)
}

func ask(handler http.Handler, method, address, kind, body string) (int, string, string) {
	request := httptest.NewRequest(method, address, strings.NewReader(body))
	if kind != "" {
		request.Header.Set("Content-Type", kind)
	}
	answer := httptest.NewRecorder()
	handler.ServeHTTP(answer, For(request, noor))
	return answer.Code, strings.TrimSpace(answer.Body.String()), answer.Header().Get("Location")
}

func TestAnswers(t *testing.T) {
	handler := start(t)
	const kind = "application/json"
	for _, c := range []struct {
		method, address, kind, body string
		status                      int
		want                        string
	}{
		{"GET", "/search?q=ladder", "", "", 200,
			`{"query":"ladder","hits":[{"source":"a.txt","title":"Shed","score":0.1386,"excerpt":"The ladder is new."}]}`},
		{"GET", "/search?q=broken", "", "", 500, `{"error":"something went wrong in Aimee"}`},
		{"GET", "/search?q=ladder+and+and", "", "", 400, `"position":12}`},
		{"GET", "/search", "", "", 400, `"position":1}`},
		{"GET", "/search?q=ladder&by=best", "", "", 200, `"source":"a.txt"`},
		{"GET", "/search?q=ladder&by=moon", "", "", 400, `{"error":"no such way to search, choose one of these: best"}`},
		{"GET", "/notes/a.txt", "", "", 200, `{"name":"a.txt","title":"Shed","text":"The ladder is new."}`},
		{"GET", "/notes/..%2Fa.txt", "", "", 404, `{"error":"there is no note with this name"}`},
		{"DELETE", "/notes/a.txt", "", "", 405, "Method Not Allowed"},
		{"POST", "/notes", kind, `{"title":"Ladder"}`, 201, `{"name":"2026-05-14-ladder.txt"}`},
		{"POST", "/notes", "text/plain", `{"title":"Ladder"}`, 415, `{"error":"send the note as application/json"}`},
		{"POST", "/notes", kind, `{"title":" "}`, 400, "up to 200 characters"},
		{"POST", "/notes", kind, `{"title":"` + strings.Repeat("a", 201) + `"}`, 400, "up to 200 characters"},
		{"POST", "/notes", kind, `title=Ladder`, 400, "needed"},
		{"POST", "/notes", kind, `{"text":"` + strings.Repeat("a", maxBody) + `"}`, 413, "64 KB"},
	} {
		status, body, _ := ask(handler, c.method, c.address, c.kind, c.body)
		if status != c.status || !strings.Contains(body, c.want) {
			t.Errorf("%s %s: got %d %s, want %d %s", c.method, c.address, status, body, c.status, c.want)
		}
	}
}

func TestLocation(t *testing.T) {
	if _, _, got := ask(start(t), "POST", "/notes", "application/json", `{"title":"Café"}`); got != "/notes/2026-05-14-caf%C3%A9.txt" {
		t.Errorf("Location: %s", got)
	}
}

func TestLists(t *testing.T) {
	if _, got, _ := ask(start(t), "GET", "/search?q=x", "", ""); got != `{"query":"x","hits":[]}` {
		t.Errorf("no hits: %s", got)
	}
}

func TestARequestFromNobodyFindsNothing(t *testing.T) {
	for address, want := range map[string]int{"/search?q=ladder": 200, "/notes/a.txt": 404} {
		answer := httptest.NewRecorder()
		start(t).ServeHTTP(answer, httptest.NewRequest("GET", address, nil)) // without For
		if answer.Code != want || strings.Contains(answer.Body.String(), "Shed") {
			t.Errorf("%s: %d %s", address, answer.Code, answer.Body)
		}
	}
}
