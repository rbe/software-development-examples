package web

import (
	"errors"
	"fmt"
	"io/fs"
	"math"
	"net/http"
	"strconv"
	"time"

	"example.org/aimee/login"
)

const (
	sessionLasts = 7 * 24 * time.Hour
	deviceLasts  = 365 * 24 * time.Hour
)

func (s *server) loginPage(w http.ResponseWriter, r *http.Request) {
	s.showLogin(w, r, http.StatusOK, "")
}

func (s *server) showLogin(w http.ResponseWriter, r *http.Request, status int, message string) {
	show(w, r, status, "login.html", view{Title: "Log in", Other: s.other.label(), Message: message, Wrong: message != ""})
}

func (s *server) login(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, maxForm)
	name, password := r.PostFormValue("name"), r.PostFormValue("password")
	who := s.counterFor(r, name)
	if wait := s.attempts.take(who); wait > 0 {
		seconds := int(math.Ceil(wait.Seconds()))
		w.Header().Set("Retry-After", strconv.Itoa(seconds))
		s.showLogin(w, r, http.StatusTooManyRequests, fmt.Sprintf("Too many wrong attempts. Wait %d seconds.", seconds))
		return
	}
	user, err := s.users.UserByPassword(name, password)
	if errors.Is(err, fs.ErrNotExist) {
		s.showLogin(w, r, http.StatusUnauthorized, "The name or the password is wrong.")
		return
	}
	if err != nil {
		failed(w, r, err)
		return
	}
	s.attempts.right(who)
	s.enter(w, r, user)
}

// counterFor says where an attempt is counted. A browser in which this user has logged in
// before has a counter of its own. All others share one, whatever name they try.
func (s *server) counterFor(r *http.Request, name string) string {
	device := s.token(r, login.Device)
	if user, err := s.users.UserByToken(login.Device, device); err == nil && user.Name == name {
		return device
	}
	return "strangers"
}

// enter begins a session for a user who has proved who they are. An older one in this browser ends.
func (s *server) enter(w http.ResponseWriter, r *http.Request, user login.User) {
	if err := s.users.DropToken(s.token(r, login.Session)); err != nil {
		failed(w, r, err)
		return
	}
	session, err := s.users.NewToken(login.Session, user, sessionLasts)
	if err != nil {
		failed(w, r, err)
		return
	}
	http.SetCookie(w, s.cookie(login.Session, session, sessionLasts))

	known, err := s.users.UserByToken(login.Device, s.token(r, login.Device))
	if err != nil || known.ID != user.ID {
		device, err := s.users.NewToken(login.Device, user, deviceLasts)
		if err != nil {
			failed(w, r, err)
			return
		}
		http.SetCookie(w, s.cookie(login.Device, device, deviceLasts))
	}
	http.Redirect(w, r, "/", http.StatusSeeOther)
}

func (s *server) logout(w http.ResponseWriter, r *http.Request) {
	if user, err := s.users.UserByToken(login.Session, s.token(r, login.Session)); err == nil {
		s.done.take(user.ID) // a deleted note does not stay in memory
	}
	if err := s.users.DropToken(s.token(r, login.Session)); err != nil {
		failed(w, r, err)
		return
	}
	http.SetCookie(w, s.cookie(login.Session, "", -time.Second))
	http.Redirect(w, r, "/login", http.StatusSeeOther)
}
