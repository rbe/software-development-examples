package api

import (
	"errors"
	"io/fs"
	"net/http/httptest"
	"strings"
	"testing"

	"example.org/aimee/query"
	"example.org/aimee/search"
	"example.org/aimee/store"
)

var shed = store.Note{Name: "a.txt", Title: "Shed", Text: "The ladder is new."}

// fake is the smallest thing that can stand behind the interface.
type fake struct{ found []store.Match }

func (f fake) Matches(node query.Node) (store.Matches, error) {
	if node.String() == "broken" {
		return store.Matches{}, errors.New("secret detail")
	}
	return store.Matches{Found: f.found, Documents: 2, With: map[string]int{"ladder": 1}}, nil
}

func (f fake) Get(name string) (store.Note, error) {
	if name != "a.txt" {
		return store.Note{}, fs.ErrNotExist
	}
	return shed, nil
}

func (f fake) Add(title, text string) (string, error) { return "a b.txt", nil }

func ask(notes fake, method, address, kind, body string) (int, string, string) {
	request := httptest.NewRequest(method, address, strings.NewReader(body))
	if kind != "" {
		request.Header.Set("Content-Type", kind)
	}
	answer := httptest.NewRecorder()
	New(search.Ways{"best": search.Best(notes)}, notes).ServeHTTP(answer, request)
	return answer.Code, strings.TrimSpace(answer.Body.String()), answer.Header().Get("Location")
}

func TestAnswers(t *testing.T) {
	one := fake{[]store.Match{{Note: shed, Shares: map[string]float64{"ladder": 0.5}}}}
	const kind = "application/json"
	for _, c := range []struct {
		method, address, kind, body string
		status                      int
		want                        string
	}{
		{"GET", "/search?q=ladder", "", "", 200,
			`{"query":"ladder","hits":[{"source":"a.txt","title":"Shed","score":0.3466,"excerpt":"The ladder is new."}]}`},
		{"GET", "/search?q=broken", "", "", 500, `{"error":"something went wrong in Aimee"}`},
		{"GET", "/search?q=ladder+and+and", "", "", 400, `"position":12}`},
		{"GET", "/search", "", "", 400, `"position":1}`},
		{"GET", "/search?q=ladder&by=best", "", "", 200, `"source":"a.txt"`},
		{"GET", "/search?q=ladder&by=moon", "", "", 400, `{"error":"choose \"best\" or \"newest\""}`},
		{"GET", "/notes/a.txt", "", "", 200, `{"name":"a.txt","title":"Shed","text":"The ladder is new."}`},
		{"GET", "/notes/..%2Fa.txt", "", "", 404, `{"error":"there is no note with this name"}`},
		{"DELETE", "/notes/a.txt", "", "", 405, "Method Not Allowed"},
		{"POST", "/notes", kind, `{"title":"Ladder"}`, 201, `{"name":"a b.txt"}`},
		{"POST", "/notes", "text/plain", `{"title":"Ladder"}`, 415, `{"error":"send the note as application/json"}`},
		{"POST", "/notes", kind, `{"title":" "}`, 400, "up to 200 characters"},
		{"POST", "/notes", kind, `{"title":"` + strings.Repeat("a", 201) + `"}`, 400, "up to 200 characters"},
		{"POST", "/notes", kind, `title=Ladder`, 400, "needed"},
		{"POST", "/notes", kind, `{"text":"` + strings.Repeat("a", maxBody) + `"}`, 413, "64 KB"},
	} {
		status, body, _ := ask(one, c.method, c.address, c.kind, c.body)
		if status != c.status || !strings.Contains(body, c.want) {
			t.Errorf("%s %s: got %d %s, want %d %s", c.method, c.address, status, body, c.status, c.want)
		}
	}
}

func TestLocation(t *testing.T) {
	if _, _, got := ask(fake{}, "POST", "/notes", "application/json", `{"title":"a b"}`); got != "/notes/a%20b.txt" {
		t.Errorf("Location: %s", got)
	}
}

func TestLists(t *testing.T) {
	if _, got, _ := ask(fake{}, "GET", "/search?q=x", "", ""); got != `{"query":"x","hits":[]}` {
		t.Errorf("no hits: %s", got)
	}
}
