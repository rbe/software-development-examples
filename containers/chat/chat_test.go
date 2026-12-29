package chat

import (
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"example.org/aimee/core"
)

// playing starts a service that always gives this answer, and keeps the last request.
func playing(t *testing.T, status int, body string) (address string, last *http.Request, sent *string) {
	last, sent = new(http.Request), new(string)
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		content, _ := io.ReadAll(r.Body)
		*last, *sent = *r, string(content)
		w.WriteHeader(status)
		io.WriteString(w, body)
	}))
	t.Cleanup(server.Close)
	return server.URL + "/v1", last, sent
}

func written(content, finish string) string {
	quoted, _ := json.Marshal(content)
	return `{"choices":[{"message":{"content":` + string(quoted) + `},"finish_reason":"` + finish + `"}],"usage":{"prompt_tokens":300,"completion_tokens":20}}`
}

func TestAnswer(t *testing.T) {
	address, last, sent := playing(t, 200, written(`{"answer":"Vera.","sources":[{"note":1,"quote":"with Vera"}]}`, "stop"))
	s, err := New(address, "small", "practice key")
	if err != nil {
		t.Fatal(err)
	}
	note := core.Note{Name: "2026-08-02-key.txt", Title: "Key", Text: "It is with Vera."}
	draft, cost, err := s.Answer(t.Context(), "Who has the key?", []core.Note{note})
	if err != nil || draft.Answer != "Vera." || draft.Sources[0] != (core.Claim{Note: 1, Quote: "with Vera"}) || cost != (core.Cost{Read: 300, Written: 20}) {
		t.Errorf("%+v %+v %v", draft, cost, err)
	}
	if last.URL.Path != "/v1/chat/completions" || last.Header.Get("Authorization") != "Bearer practice key" {
		t.Errorf("%s %v", last.URL, last.Header)
	}
	for _, part := range []string{`"model":"small"`, `"role":"system"`, `Note 1: Key\nDate: 2026-08-02\nIt is with Vera.\n\nQuestion: Who has the key?`, `"max_completion_tokens":200`} {
		if !strings.Contains(*sent, part) {
			t.Errorf("%s is missing in %s", part, *sent)
		}
	}
}

func TestUselessAnswers(t *testing.T) {
	for what, c := range map[string]struct {
		status int
		body   string
	}{
		"broken service": {500, "secret detail"},
		"no JSON":        {200, "<html>"},
		"no choice":      {200, `{"choices":[]}`},
		"cut off":        {200, written(`{"answer":"The`, "length")},
		"chatty":         {200, written(`Sure! Here is your answer.`, "stop")},
	} {
		address, _, _ := playing(t, c.status, c.body)
		s, _ := New(address, "small", "")
		_, _, err := s.Answer(t.Context(), "Who?", nil)
		if !errors.Is(err, core.ErrNoModel) || strings.Contains(err.Error(), "secret") {
			t.Errorf("%s: %v", what, err)
		}
	}
	s, _ := New("http://127.0.0.1:1/v1", "small", "")
	if _, _, err := s.Query(t.Context(), "Who?", "2026-05-14"); !errors.Is(err, core.ErrNoModel) {
		t.Errorf("nobody there: %v", err)
	}
}

func TestTheKeyNeedsEncryption(t *testing.T) {
	for _, c := range []struct {
		address, key string
		good         bool
	}{
		{"http://127.0.0.1:8090/v1", "", true},
		{"http://127.0.0.1:8090/v1", "key", true},
		{"http://model:8090/v1", "", true}, // a neighbor in the same network
		{"http://model:8090/v1", "key", false},
		{"https://model.example/v1", "key", true},
		{"model.example/v1", "", false},
	} {
		if _, err := New(c.address, "small", c.key); (err == nil) != c.good {
			t.Errorf("%s with key %q: %v", c.address, c.key, err)
		}
	}
}

func TestQuestionsGoNowhereElse(t *testing.T) {
	elsewhere := httptest.NewServer(http.HandlerFunc(func(http.ResponseWriter, *http.Request) {
		t.Error("a question went to another address")
	}))
	defer elsewhere.Close()
	service := httptest.NewServer(http.RedirectHandler(elsewhere.URL, http.StatusTemporaryRedirect))
	defer service.Close()
	s, _ := New(service.URL, "small", "key")
	if _, _, err := s.Answer(t.Context(), "Who?", nil); err == nil {
		t.Error("no error")
	}
}
