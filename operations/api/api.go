// Package api is the HTTP interface of Aimee. It turns requests into questions to the core.
package api

import (
	"context"
	"encoding/json"
	"errors"
	"io/fs"
	"log/slog"
	"math"
	"mime"
	"net/http"
	"net/url"

	"example.org/aimee/core"
	"example.org/aimee/query"
)

// Hit is a core.Hit in JSON.
type Hit struct {
	Source  string  `json:"source"`
	Title   string  `json:"title"`
	Score   float64 `json:"score"`
	Excerpt string  `json:"excerpt"`
}

// Note is a core.Note in JSON.
type Note struct {
	Name  string `json:"name"`
	Title string `json:"title"`
	Text  string `json:"text"`
}

// Answer is what a search returns.
type Answer struct {
	Query string `json:"query"`
	Hits  []Hit  `json:"hits"`
}

// Problem says what went wrong. Position is the place in a query, from 1.
type Problem struct {
	Error    string `json:"error"`
	Position int    `json:"position,omitempty"`
}

const maxBody = 64 << 10 // bytes in a request

type server struct{ aimee *core.Aimee }

type key struct{}

// For names the user who sends a request. Without it, the request is from nobody and finds nothing.
func For(r *http.Request, owner core.Owner) *http.Request {
	return r.WithContext(context.WithValue(r.Context(), key{}, owner))
}

func ownerOf(r *http.Request) core.Owner {
	owner, _ := r.Context().Value(key{}).(core.Owner)
	return owner
}

// New returns the handler for all addresses of the interface. It expects requests from For.
func New(aimee *core.Aimee) http.Handler {
	s := server{aimee}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /search", s.search)
	mux.HandleFunc("GET /notes/{name}", s.read)
	mux.HandleFunc("POST /notes", s.add)
	mux.HandleFunc("POST /ask", s.ask)
	return mux
}

func (s server) search(w http.ResponseWriter, r *http.Request) {
	text := r.URL.Query().Get("q")
	found, err := s.aimee.Search(r.Context(), ownerOf(r), r.URL.Query().Get("by"), text)
	var mistake *query.Error
	if errors.As(err, &mistake) {
		send(w, http.StatusBadRequest, Problem{mistake.Message, mistake.Position})
		return
	}
	if errors.Is(err, core.ErrUnknown) {
		send(w, http.StatusBadRequest, Problem{Error: err.Error()})
		return
	}
	if errors.Is(err, core.ErrNoMeaning) {
		slog.WarnContext(r.Context(), "no meaning", "error", err)
		send(w, http.StatusServiceUnavailable, Problem{Error: core.ErrNoMeaning.Error()})
		return
	}
	if err != nil {
		failed(w, r, err)
		return
	}
	hits := []Hit{} // in JSON [] and not null
	for _, hit := range found {
		hit.Score = math.Round(hit.Score*1e4) / 1e4
		hits = append(hits, Hit(hit))
	}
	send(w, http.StatusOK, Answer{Query: text, Hits: hits})
}

func (s server) read(w http.ResponseWriter, r *http.Request) {
	note, err := s.aimee.Get(ownerOf(r), r.PathValue("name"))
	if errors.Is(err, fs.ErrNotExist) {
		send(w, http.StatusNotFound, Problem{Error: "there is no note with this name"})
		return
	}
	if err != nil {
		failed(w, r, err)
		return
	}
	send(w, http.StatusOK, Note(note))
}

func (s server) add(w http.ResponseWriter, r *http.Request) {
	// A web page from elsewhere can send a form to this computer, but not this type.
	if kind, _, _ := mime.ParseMediaType(r.Header.Get("Content-Type")); kind != "application/json" {
		send(w, http.StatusUnsupportedMediaType, Problem{Error: "send the note as application/json"})
		return
	}
	var note struct{ Title, Text string }
	err := json.NewDecoder(http.MaxBytesReader(w, r.Body, maxBody)).Decode(&note)
	var tooLarge *http.MaxBytesError
	if errors.As(err, &tooLarge) {
		send(w, http.StatusRequestEntityTooLarge, Problem{Error: "a note may have up to 64 KB"})
		return
	}
	if err != nil {
		send(w, http.StatusBadRequest, Problem{Error: "needed: JSON with a title and a text"})
		return
	}
	name, err := s.aimee.Add(ownerOf(r), note.Title, note.Text)
	var refused core.Refused
	if errors.As(err, &refused) {
		send(w, http.StatusBadRequest, Problem{Error: refused.Error()})
		return
	}
	if err != nil {
		failed(w, r, err)
		return
	}
	w.Header().Set("Location", "/notes/"+url.PathEscape(name))
	send(w, http.StatusCreated, struct {
		Name string `json:"name"`
	}{name})
}

// failed keeps the details for the log. They are nobody else's business.
func failed(w http.ResponseWriter, r *http.Request, err error) {
	slog.ErrorContext(r.Context(), "failed", "error", err)
	send(w, http.StatusInternalServerError, Problem{Error: "something went wrong in Aimee"})
}

func send(w http.ResponseWriter, status int, answer any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store") // notes are private
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(answer); err != nil {
		slog.Warn("not sent", "error", err) // the other side has gone
	}
}
