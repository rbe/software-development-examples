// Package api is the HTTP interface of Aimee. It knows nothing about folders or indexes.
package api

import (
	"encoding/json"
	"errors"
	"io/fs"
	"log"
	"mime"
	"net/http"
	"net/url"
	"strings"
	"unicode/utf8"

	"example.org/aimee/query"
)

// Notes is what the interface needs from the rest of Aimee.
type Notes interface {
	Search(node query.Node) ([]Hit, error)           // the best first
	Get(name string) (Note, error)                   // fs.ErrNotExist if there is none
	Add(title, text string) (name string, err error) // never replaces a note
}

// Hit is one note that a search has found.
type Hit struct {
	Source  string  `json:"source"`
	Title   string  `json:"title"`
	Score   float64 `json:"score"`
	Excerpt string  `json:"excerpt"`
}

// Note is one note with its whole text.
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

const (
	maxHits  = 100
	maxBody  = 64 << 10 // bytes in a request
	maxTitle = 200      // characters
)

type server struct{ notes Notes }

// New returns the handler for all addresses of the interface.
func New(notes Notes) http.Handler {
	s := server{notes}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /search", s.search)
	mux.HandleFunc("GET /notes/{name}", s.read)
	mux.HandleFunc("POST /notes", s.add)
	return mux
}

func (s server) search(w http.ResponseWriter, r *http.Request) {
	text := r.URL.Query().Get("q")
	node, err := query.Parse(text)
	var mistake *query.Error
	if errors.As(err, &mistake) {
		send(w, http.StatusBadRequest, Problem{mistake.Message, mistake.Position})
		return
	}
	hits, err := s.notes.Search(node)
	if err != nil {
		failed(w, err)
		return
	}
	hits = append([]Hit{}, hits[:min(len(hits), maxHits)]...) // [] and not null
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
	send(w, http.StatusOK, note)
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
	title := strings.Join(strings.Fields(note.Title), " ")
	if err != nil || title == "" || utf8.RuneCountInString(title) > maxTitle {
		send(w, http.StatusBadRequest, Problem{Error: "needed: JSON with a title of up to 200 characters, and a text"})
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
