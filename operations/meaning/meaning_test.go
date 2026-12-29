package meaning

import (
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"

	"example.org/aimee/core"
)

func TestAnswers(t *testing.T) {
	service := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(r.Body)
		switch r.Method + " " + r.URL.Path + " " + string(body) {
		case "GET /model null":
			io.WriteString(w, `{"model":"small"}`)
		case `POST /document {"text":"In the shed.","title":"Ladder"}`:
			io.WriteString(w, `{"pieces":[{"start":0,"length":12,"vector":[0.6,0.8]}]}`)
		case `POST /question {"text":"ladder?"}`:
			io.WriteString(w, `{"vector":[1,0]}`)
		case `POST /question {"text":"too much"}`:
			w.WriteHeader(422)
		case `POST /question {"text":"broken"}`:
			io.WriteString(w, `<html>`)
		default:
			w.WriteHeader(502)
		}
	}))
	defer service.Close()
	s := New(service.URL + "/")
	if model, err := s.Model(t.Context()); model != "small" || err != nil {
		t.Errorf("%q %v", model, err)
	}
	pieces, err := s.Document(t.Context(), "Ladder", "In the shed.")
	if err != nil || len(pieces) != 1 || pieces[0].Length != 12 || pieces[0].Vector[1] != 0.8 {
		t.Errorf("%v %v", pieces, err)
	}
	if vector, err := s.Question(t.Context(), "ladder?"); len(vector) != 2 || err != nil {
		t.Errorf("%v %v", vector, err)
	}
	if _, err := s.Question(t.Context(), "too much"); err == nil || errors.Is(err, core.ErrNoMeaning) {
		t.Errorf("a refused text counts as a model that is gone: %v", err)
	}
	for _, text := range []string{"broken", "anything else"} {
		if _, err := s.Question(t.Context(), text); !errors.Is(err, core.ErrNoMeaning) {
			t.Errorf("%s: %v", text, err)
		}
	}
	service.Close()
	if _, err := s.Model(t.Context()); !errors.Is(err, core.ErrNoMeaning) {
		t.Errorf("nobody there: %v", err)
	}
}

func TestNotesGoNowhereElse(t *testing.T) {
	elsewhere := httptest.NewServer(http.HandlerFunc(func(http.ResponseWriter, *http.Request) {
		t.Error("a note went to another address")
	}))
	defer elsewhere.Close()
	service := httptest.NewServer(http.RedirectHandler(elsewhere.URL, http.StatusTemporaryRedirect))
	defer service.Close()
	if _, err := New(service.URL).Document(t.Context(), "Ladder", "In the shed."); err == nil {
		t.Error("no error")
	}
}
