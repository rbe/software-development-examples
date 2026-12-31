package web

import (
	"errors"
	"fmt"
	"io/fs"
	"net/http"
	"net/url"
	"strings"
	"unicode/utf8"

	"example.org/aimee/api"
	"example.org/aimee/query"
	"example.org/aimee/store"
)

const (
	maxHits  = 100
	maxForm  = 256 << 10 // bytes in a form
	maxTitle = 200       // characters
)

// view is what the templates may show.
type view struct {
	Title   string
	User    string
	Other   string // the name of the other service for the login
	Message string
	Wrong   bool // the message is about a mistake
	Query   string
	Hits    []api.Hit
	Note    api.Note
}

func (s *server) search(w http.ResponseWriter, r *http.Request, user store.User) {
	v := view{Title: "Aimee", User: user.Name, Other: s.other.label(), Query: r.URL.Query().Get("q")}
	if v.Query == "" {
		show(w, http.StatusOK, "search.html", v)
		return
	}
	node, err := query.Parse(v.Query)
	if err != nil {
		v.Message, v.Wrong = err.Error(), true
		show(w, http.StatusBadRequest, "search.html", v)
		return
	}
	hits, err := s.store.Search(node)
	if err != nil {
		failed(w, err)
		return
	}
	v.Hits = hits[:min(len(hits), maxHits)]
	v.Message = fmt.Sprintf("Notes found: %d", len(v.Hits))
	show(w, http.StatusOK, "search.html", v)
}

func (s *server) note(w http.ResponseWriter, r *http.Request, user store.User) {
	note, err := s.store.Get(r.PathValue("name"))
	if errors.Is(err, fs.ErrNotExist) {
		http.Error(w, "There is no note with this name.", http.StatusNotFound)
		return
	}
	if err != nil {
		failed(w, err)
		return
	}
	show(w, http.StatusOK, "note.html", view{Title: note.Title, User: user.Name, Note: note})
}

func (s *server) newNote(w http.ResponseWriter, r *http.Request, user store.User) {
	show(w, http.StatusOK, "new.html", view{Title: "New note", User: user.Name})
}

func (s *server) add(w http.ResponseWriter, r *http.Request, user store.User) {
	r.Body = http.MaxBytesReader(w, r.Body, maxForm)
	if err := r.ParseForm(); err != nil {
		http.Error(w, "The form is too large or damaged.", http.StatusBadRequest)
		return
	}
	title := strings.Join(strings.Fields(r.PostForm.Get("title")), " ")
	text := strings.ReplaceAll(r.PostForm.Get("text"), "\r\n", "\n") // forms send \r\n
	if n := utf8.RuneCountInString(title); n == 0 || n > maxTitle || !utf8.ValidString(title+text) {
		show(w, http.StatusBadRequest, "new.html", view{Title: "New note", User: user.Name,
			Message: "A note needs a title of up to 200 characters.", Wrong: true, Note: api.Note{Title: title, Text: text}})
		return
	}
	name, err := s.store.Add(title, text)
	if err != nil {
		failed(w, err)
		return
	}
	http.Redirect(w, r, "/note/"+url.PathEscape(name), http.StatusSeeOther)
}
