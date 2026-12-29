package web

import (
	"errors"
	"io/fs"
	"net/http"
	"net/url"
	"sync"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/login"
)

// command is something that a user has done and can take back.
type command struct {
	label  string // for the button
	page   string // where to go afterwards
	undo   func() error
	number int // which one it was
}

const undoLasts = time.Hour

// history remembers the last command of each user for an hour, or until the user logs out or aimeed stops.
type history struct {
	lock  sync.Mutex
	last  map[int64]command
	count int
}

func newHistory() *history { return &history{last: map[int64]command{}} }

func (h *history) add(user int64, c command) {
	h.lock.Lock()
	defer h.lock.Unlock()
	h.count++
	c.number = h.count
	h.last[user] = c
	time.AfterFunc(undoLasts, func() { // a deleted note does not stay in memory
		h.lock.Lock()
		defer h.lock.Unlock()
		if h.last[user].number == c.number {
			delete(h.last, user)
		}
	})
}

// take hands out the last command and forgets it, so that nobody takes it back twice.
func (h *history) take(user int64) (command, bool) {
	h.lock.Lock()
	defer h.lock.Unlock()
	c, found := h.last[user]
	delete(h.last, user)
	return c, found
}

func (h *history) label(user int64) string {
	h.lock.Lock()
	defer h.lock.Unlock()
	return h.last[user].label
}

func (s *server) remove(w http.ResponseWriter, r *http.Request, user login.User) {
	owner := core.Owner(user.ID)
	note, err := s.aimee.Remove(owner, r.PathValue("name"))
	if errors.Is(err, fs.ErrNotExist) {
		http.Error(w, "There is no note with this name.", http.StatusNotFound)
		return
	}
	if errors.Is(err, core.ErrHasFile) {
		http.Error(w, "This note is a file in the folder of notes. Delete the file.", http.StatusConflict)
		return
	}
	if err != nil {
		failed(w, r, err)
		return
	}
	s.done.add(user.ID, command{
		label: note.Title,
		page:  "/note/" + url.PathEscape(note.Name),
		undo:  func() error { return s.aimee.Restore(owner, note) },
	})
	http.Redirect(w, r, "/", http.StatusSeeOther)
}

func (s *server) undo(w http.ResponseWriter, r *http.Request, user login.User) {
	c, found := s.done.take(user.ID)
	if !found {
		http.Error(w, "There is nothing to bring back.", http.StatusNotFound)
		return
	}
	if err := c.undo(); err != nil {
		s.done.add(user.ID, c) // it can be tried again
		failed(w, r, err)
		return
	}
	http.Redirect(w, r, c.page, http.StatusSeeOther)
}
