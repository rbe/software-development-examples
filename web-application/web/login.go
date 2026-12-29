package web

import (
	"errors"
	"fmt"
	"io/fs"
	"math"
	"net/http"
	"strconv"
	"time"

	"example.org/aimee/store"
)

const (
	sessionLasts = 7 * 24 * time.Hour
	deviceLasts  = 365 * 24 * time.Hour
)

func (s *server) loginPage(w http.ResponseWriter, r *http.Request) {
	s.showLogin(w, http.StatusOK, "")
}

func (s *server) showLogin(w http.ResponseWriter, status int, message string) {
	show(w, status, "login.html", view{Title: "Log in", Other: s.other.label(), Message: message, Wrong: message != ""})
}

func (s *server) login(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, maxForm)
	name, password := r.PostFormValue("name"), r.PostFormValue("password")
	who := s.counterFor(r, name)
	if wait := s.attempts.take(who); wait > 0 {
		seconds := int(math.Ceil(wait.Seconds()))
		w.Header().Set("Retry-After", strconv.Itoa(seconds))
		s.showLogin(w, http.StatusTooManyRequests, fmt.Sprintf("Too many wrong attempts. Wait %d seconds.", seconds))
		return
	}
	user, err := s.store.User(name)
	if errors.Is(err, fs.ErrNotExist) {
		user = store.User{Password: nobody}
	} else if err != nil {
		failed(w, err)
		return
	}
	if !Check(password, user.Password) {
		s.showLogin(w, http.StatusUnauthorized, "The name or the password is wrong.")
		return
	}
	s.attempts.right(who)
	s.enter(w, r, user)
}

// counterFor says where an attempt is counted. A browser in which this user has logged in
// before has a counter of its own. All others share one, whatever name they try.
func (s *server) counterFor(r *http.Request, name string) string {
	device := s.token(r, store.Device)
	if user, err := s.store.UserByToken(store.Device, device); err == nil && user.Name == name {
		return device
	}
	return "strangers"
}

// enter begins a session for a user who has proved who they are. An older one in this browser ends.
func (s *server) enter(w http.ResponseWriter, r *http.Request, user store.User) {
	if err := s.store.DropToken(s.token(r, store.Session)); err != nil {
		failed(w, err)
		return
	}
	session, err := s.store.NewToken(store.Session, user, sessionLasts)
	if err != nil {
		failed(w, err)
		return
	}
	http.SetCookie(w, s.cookie(store.Session, session, sessionLasts))

	known, err := s.store.UserByToken(store.Device, s.token(r, store.Device))
	if err != nil || known.ID != user.ID {
		device, err := s.store.NewToken(store.Device, user, deviceLasts)
		if err != nil {
			failed(w, err)
			return
		}
		http.SetCookie(w, s.cookie(store.Device, device, deviceLasts))
	}
	http.Redirect(w, r, "/", http.StatusSeeOther)
}

func (s *server) logout(w http.ResponseWriter, r *http.Request) {
	if err := s.store.DropToken(s.token(r, store.Session)); err != nil {
		failed(w, err)
		return
	}
	http.SetCookie(w, s.cookie(store.Session, "", -time.Second))
	http.Redirect(w, r, "/login", http.StatusSeeOther)
}
