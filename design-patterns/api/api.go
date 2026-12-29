// Package api is the HTTP interface of Aimee. It knows nothing about folders or indexes.
package api

import (
	"encoding/json"
	"errors"
	"io/fs"
	"log"
	"math"
	"mime"
	"net/http"
	"net/url"

	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/search"
	"example.org/aimee/store"
)

// Notes is what the interface needs from the rest of Aimee.
type Notes interface {
	Get(name string) (store.Note, error)             // as in store.Reader
	Add(title, text string) (name string, err error) // as in store.Writer
}

// Hit is a search.Hit in JSON.
type Hit struct {
	Source  string  `json:"source"`
	Title   string  `json:"title"`
	Score   float64 `json:"score"`
	Excerpt string  `json:"excerpt"`
}

// Note is a store.Note in JSON.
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

type server struct {
	ways  search.Ways
	notes Notes
}

// New returns the handler for all addresses of the interface.
func New(ways search.Ways, notes Notes) http.Handler {
	s := server{ways, notes}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /search", s.search)
	mux.HandleFunc("GET /notes/{name}", s.read)
	mux.HandleFunc("POST /notes", s.add)
	return mux
}

func (s server) search(w http.ResponseWriter, r *http.Request) {
	text := r.URL.Query().Get("q")
	found, err := s.ways.Find(r.URL.Query().Get("by"), text)
	var mistake *query.Error
	if errors.As(err, &mistake) {
		send(w, http.StatusBadRequest, Problem{mistake.Message, mistake.Position})
		return
	}
	if errors.Is(err, search.ErrUnknown) {
		send(w, http.StatusBadRequest, Problem{Error: err.Error()})
		return
	}
	if err != nil {
		failed(w, err)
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
	note, err := s.notes.Get(r.PathValue("name"))
	if errors.Is(err, fs.ErrNotExist) {
		send(w, http.StatusNotFound, Problem{Error: "there is no note with this name"})
		return
	}
	if err != nil {
		failed(w, err)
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
	title, err := document.CleanTitle(note.Title)
	if err != nil {
		send(w, http.StatusBadRequest, Problem{Error: err.Error()})
		return
	}
	name, err := s.notes.Add(title, note.Text)
	if err != nil {
		failed(w, err)
		return
	}
	w.Header().Set("Location", "/notes/"+url.PathEscape(name))
	send(w, http.StatusCreated, struct {
		Name string `json:"name"`
	}{name})
}

// failed keeps the details for the log. They are nobody else's business.
func failed(w http.ResponseWriter, err error) {
	log.Println("Failed:", err)
	send(w, http.StatusInternalServerError, Problem{Error: "something went wrong in Aimee"})
}

func send(w http.ResponseWriter, status int, answer any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store") // notes are private
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(answer); err != nil {
		log.Println("Not sent:", err) // the other side has gone
	}
}
