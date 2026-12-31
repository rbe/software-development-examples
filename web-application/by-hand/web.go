// Package web is the part of Aimee that people see. This is its first version, with one page.
package web

import (
	"bytes"
	"embed"
	"errors"
	"html/template"
	"io/fs"
	"log"
	"net/http"

	"example.org/aimee/api"
	"example.org/aimee/store"
)

//go:embed templates
var files embed.FS

var pages = template.Must(template.ParseFS(files, "templates/*.html"))

type server struct{ store *store.Store }

// view is what the templates may show.
type view struct{ Note api.Note }

// New returns the handler for everything that aimeed answers.
func New(notes *store.Store, host string) http.Handler {
	s := &server{notes}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /note/{name}", s.note)
	mux.Handle("/", api.New(notes))
	return mux
}

func (s *server) note(w http.ResponseWriter, r *http.Request) {
	note, err := s.store.Get(r.PathValue("name"))
	if errors.Is(err, fs.ErrNotExist) {
		http.Error(w, "There is no note with this name.", http.StatusNotFound)
		return
	}
	if err != nil {
		failed(w, err)
		return
	}
	show(w, http.StatusOK, "note.html", view{Note: note})
}

// show fills a template. It writes nothing before the whole page is ready.
func show(w http.ResponseWriter, status int, name string, data any) {
	var page bytes.Buffer
	if err := pages.ExecuteTemplate(&page, name, data); err != nil {
		failed(w, err)
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.WriteHeader(status)
	page.WriteTo(w)
}

func failed(w http.ResponseWriter, err error) {
	log.Println("Failed:", err)
	http.Error(w, "Something went wrong in Aimee.", http.StatusInternalServerError)
}
