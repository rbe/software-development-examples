package web

import (
	"errors"
	"fmt"
	"io/fs"
	"log"
	"net/http"
	"net/url"
	"strings"

	"example.org/aimee/core"
	"example.org/aimee/feature"
	"example.org/aimee/login"
	"example.org/aimee/query"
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
	Meaning bool   // Aimee can search by meaning
	Ask     bool   // Aimee can answer questions
	Undo    string // what can be brought back
	Hits    []core.Hit
	Latest  []core.Hit // for the empty page
	Note    core.Note
	Related []core.Hit
}

func (s *server) search(w http.ResponseWriter, r *http.Request, user login.User) {
	v := view{Title: "Aimee", User: user.Name, Other: s.other.label(), Query: r.URL.Query().Get("q"),
		By: r.URL.Query().Get("by"), Undo: s.done.label(user.ID), Meaning: s.aimee.Has("both"),
		Ask: s.aimee.CanAnswer()}
	if v.By == "" && v.Meaning {
		v.By = "both" // for people. Programs that name no way still get the best hits for the words
	}
	if v.Query == "" {
		if s.features.On(feature.Latest, user.Name) {
			latest, err := s.latest(user)
			if err != nil {
				failed(w, err)
				return
			}
			v.Latest = latest
		}
		show(w, http.StatusOK, "search.html", v)
		return
	}
	hits, err := s.aimee.Search(core.Owner(user.ID), v.By, v.Query)
	var mistake *query.Error
	if errors.As(err, &mistake) || errors.Is(err, core.ErrUnknown) {
		v.Message, v.Wrong = err.Error(), true
		show(w, http.StatusBadRequest, "search.html", v)
		return
	}
	if errors.Is(err, core.ErrNoMeaning) {
		log.Println("Failed:", err)
		v.Message, v.Wrong = core.ErrNoMeaning.Error(), true
		show(w, http.StatusServiceUnavailable, "search.html", v)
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

// latest returns the five newest notes with a date.
func (s *server) latest(user login.User) ([]core.Hit, error) {
	hits, err := s.aimee.Search(core.Owner(user.ID), "newest", "since:1900-01")
	return hits[:min(len(hits), 5)], err
}

func (s *server) note(w http.ResponseWriter, r *http.Request, user login.User) {
	note, err := s.aimee.Get(core.Owner(user.ID), r.PathValue("name"))
	if errors.Is(err, fs.ErrNotExist) {
		http.Error(w, "There is no note with this name.", http.StatusNotFound)
		return
	}
	if err != nil {
		failed(w, err)
		return
	}
	related, err := s.aimee.Related(core.Owner(user.ID), note.Name)
	if err != nil {
		failed(w, err)
		return
	}
	show(w, http.StatusOK, "note.html", view{Title: note.Title, User: user.Name, Note: note, Related: related})
}

func (s *server) newNote(w http.ResponseWriter, r *http.Request, user login.User) {
	show(w, http.StatusOK, "new.html", view{Title: "New note", User: user.Name})
}

func (s *server) add(w http.ResponseWriter, r *http.Request, user login.User) {
	r.Body = http.MaxBytesReader(w, r.Body, maxForm)
	if err := r.ParseForm(); err != nil {
		http.Error(w, "The form is too large or damaged.", http.StatusBadRequest)
		return
	}
	text := strings.ReplaceAll(r.PostForm.Get("text"), "\r\n", "\n") // forms send \r\n
	name, err := s.aimee.Add(core.Owner(user.ID), r.PostForm.Get("title"), text)
	var refused core.Refused
	if errors.As(err, &refused) {
		show(w, http.StatusBadRequest, "new.html", view{Title: "New note", User: user.Name,
			Message: "Not saved: " + refused.Error(), Wrong: true,
			Note: core.Note{Title: r.PostForm.Get("title"), Text: text}})
		return
	}
	if err != nil {
		failed(w, err)
		return
	}
	http.Redirect(w, r, "/note/"+url.PathEscape(name), http.StatusSeeOther)
}
