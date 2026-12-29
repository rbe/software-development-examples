package web

import (
	"errors"
	"fmt"
	"io/fs"
	"net/http"
	"net/url"
	"strings"
	"unicode/utf8"

	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/search"
	"example.org/aimee/store"
)

const maxForm = 256 << 10 // bytes in a form

// view is what the templates may show.
type view struct {
	Title   string
	User    string
	Other   string // the name of the other service for the login
	Message string
	Wrong   bool // the message is about a mistake
	Query   string
	By      string // the way to search
	Undo    string // what can be brought back
	Hits    []search.Hit
	Note    store.Note
}

func (s *server) search(w http.ResponseWriter, r *http.Request, user store.User) {
	v := view{Title: "Aimee", User: user.Name, Other: s.other.label(), Query: r.URL.Query().Get("q"),
		By: r.URL.Query().Get("by"), Undo: s.done.label(user.ID)}
	if v.Query == "" {
		show(w, http.StatusOK, "search.html", v)
		return
	}
	hits, err := s.ways.Find(v.By, v.Query)
	var mistake *query.Error
	if errors.As(err, &mistake) || errors.Is(err, search.ErrUnknown) {
		v.Message, v.Wrong = err.Error(), true
		show(w, http.StatusBadRequest, "search.html", v)
		return
	}
	if err != nil {
		failed(w, err)
		return
	}
	v.Hits = hits
	v.Message = fmt.Sprintf("Notes found: %d", len(hits))
	show(w, http.StatusOK, "search.html", v)
}

func (s *server) note(w http.ResponseWriter, r *http.Request, user store.User) {
	note, err := s.notes.Get(r.PathValue("name"))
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
	text := strings.ReplaceAll(r.PostForm.Get("text"), "\r\n", "\n") // forms send \r\n
	title, err := document.CleanTitle(r.PostForm.Get("title"))
	if err == nil && !utf8.ValidString(text) {
		err = errors.New("the text is not in UTF-8")
	}
	if err != nil {
		show(w, http.StatusBadRequest, "new.html", view{Title: "New note", User: user.Name,
			Message: "Not saved: " + err.Error(), Wrong: true,
			Note: store.Note{Title: r.PostForm.Get("title"), Text: text}})
		return
	}
	name, err := s.notes.Add(title, text)
	if err != nil {
		failed(w, err)
		return
	}
	http.Redirect(w, r, "/note/"+url.PathEscape(name), http.StatusSeeOther)
}
