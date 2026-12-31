// Package web is the part of Aimee that people see: its pages. The interface for programs stands behind the same guard.
package web

import (
	"bytes"
	"embed"
	"html/template"
	"log"
	"net/http"

	"example.org/aimee/api"
	"example.org/aimee/store"
)

//go:embed templates static
var files embed.FS

var pages = template.Must(template.ParseFS(files, "templates/*.html"))

type server struct {
	store *store.Store
	host  string // of our own address, such as 127.0.0.1:8080
}

// New returns the handler for everything that aimeed answers. The host is the one that
// the browser sees, such as 127.0.0.1:8080.
func New(notes *store.Store, host string) http.Handler {
	s := &server{notes, host}

	mux := http.NewServeMux()
	mux.Handle("GET /static/", http.FileServerFS(files))
	mux.HandleFunc("GET /{$}", s.search)
	mux.HandleFunc("GET /note/{name}", s.note)
	mux.HandleFunc("GET /new", s.newNote)
	mux.HandleFunc("POST /new", s.add)

	programs := api.New(notes)
	mux.Handle("/search", programs)
	mux.Handle("/notes", programs)
	mux.Handle("/notes/", programs)
	return s.guard(http.NewCrossOriginProtection().Handler(mux))
}

// guard stands in front of every request. It accepts only those that name our own address.
func (s *server) guard(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Host != s.host {
			http.Error(w, "Aimee has another address: "+s.host, http.StatusMisdirectedRequest)
			return
		}
		w.Header().Set("X-Content-Type-Options", "nosniff")
		next.ServeHTTP(w, r)
	})
}

// show fills a template. It writes nothing before the whole page is ready.
func show(w http.ResponseWriter, status int, name string, data any) {
	var page bytes.Buffer
	if err := pages.ExecuteTemplate(&page, name, data); err != nil {
		failed(w, err)
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store") // notes are private
	w.WriteHeader(status)
	page.WriteTo(w)
}

func failed(w http.ResponseWriter, err error) {
	log.Println("Failed:", err)
	http.Error(w, "Something went wrong in Aimee.", http.StatusInternalServerError)
}
