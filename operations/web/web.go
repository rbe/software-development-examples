// Package web is the part of Aimee that people see: pages and login. Nothing gets past its guards,
// the interface for programs included.
package web

import (
	"bytes"
	"embed"
	"errors"
	"html/template"
	"io/fs"
	"log/slog"
	"net/http"
	"net/url"
	"time"

	"example.org/aimee/api"
	"example.org/aimee/core"
	"example.org/aimee/feature"
	"example.org/aimee/login"
)

//go:embed templates static
var files embed.FS

var pages = template.Must(template.ParseFS(files, "templates/*.html"))

// Users answers what the pages have to know about people. Each question gets the smallest answer.
type Users interface {
	UserByPassword(name, password string) (login.User, error)
	UserByToken(kind, token string) (login.User, error)
	UserByIdentity(issuer, subject string) (login.User, error)
	Connect(user login.User, issuer, subject string) error
	NewToken(kind string, user login.User, lasts time.Duration) (string, error)
	DropToken(token string) error
}

type server struct {
	aimee    *core.Aimee
	users    Users
	host     string // of our own address, such as 127.0.0.1:8080
	https    bool
	other    *Other // nil if there is no other service
	attempts *limiter
	done     *history
	features feature.Flags
}

// New returns the handler for everything that aimeed answers. The address is the one that
// the browser sees, such as https://aimee.example. Without another service for the login, other is nil.
// features says which new parts are switched on.
func New(aimee *core.Aimee, users Users, address string, other *Other, features feature.Flags) (http.Handler, error) {
	own, err := url.Parse(address)
	if err != nil {
		return nil, err
	}
	s := &server{aimee, users, own.Host, own.Scheme == "https", other, newLimiter(), newHistory(), features}

	mux := http.NewServeMux()
	mux.Handle("GET /static/", http.FileServerFS(files))
	mux.HandleFunc("GET /login", s.loginPage)
	mux.HandleFunc("POST /login", s.login)
	mux.HandleFunc("POST /logout", s.logout)
	if other != nil {
		mux.HandleFunc("POST /login/other", s.leave)
		mux.HandleFunc("GET /login/back", s.comeBack)
	}
	mux.Handle("GET /{$}", s.members(s.search, toLogin))
	mux.Handle("GET /note/{name}", s.members(s.note, toLogin))
	mux.Handle("POST /note/{name}/delete", s.members(s.remove, toLogin))
	mux.Handle("POST /undo", s.members(s.undo, toLogin))
	mux.Handle("GET /new", s.members(s.newNote, toLogin))
	mux.Handle("POST /new", s.members(s.add, toLogin))

	if aimee.CanAnswer() {
		mux.Handle("GET /question", s.members(s.question, toLogin))
		mux.Handle("POST /question", s.members(s.reply, toLogin))
		mux.Handle("POST /question/found", s.members(s.found, toLogin))
	}

	programs := api.New(aimee)
	answer := s.members(func(w http.ResponseWriter, r *http.Request, user login.User) {
		programs.ServeHTTP(w, api.For(r, core.Owner(user.ID)))
	}, noAnswer)
	mux.Handle("/search", answer)
	mux.Handle("/notes", answer)
	mux.Handle("/notes/", answer)
	mux.Handle("/ask", answer)
	return s.guard(http.NewCrossOriginProtection().Handler(mux)), nil
}

// guard stands in front of every request, before anybody asks who is there.
func (s *server) guard(next http.Handler) http.Handler {
	policy := "default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; " +
		"base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
	if s.other != nil {
		policy += " " + s.other.origin // the button leads there by way of a form
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Host != s.host {
			http.Error(w, "Aimee has another address: "+s.host, http.StatusMisdirectedRequest)
			return
		}
		w.Header().Set("Content-Security-Policy", policy)
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Referrer-Policy", "same-origin")
		next.ServeHTTP(w, r)
	})
}

type page func(w http.ResponseWriter, r *http.Request, user login.User)

// members calls next only for a user who is logged in, and refuse for everybody else.
func (s *server) members(next page, refuse http.HandlerFunc) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		user, err := s.users.UserByToken(login.Session, s.token(r, login.Session))
		if errors.Is(err, fs.ErrNotExist) {
			refuse(w, r)
			return
		}
		if err != nil {
			failed(w, r, err)
			return
		}
		next(w, r, user)
	})
}

func toLogin(w http.ResponseWriter, r *http.Request) {
	http.Redirect(w, r, "/login", http.StatusSeeOther)
}

func noAnswer(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(http.StatusUnauthorized)
	w.Write([]byte(`{"error":"log in first"}` + "\n"))
}

// cookie makes a cookie that only the server can read, and that no other site can send in a form.
func (s *server) cookie(name, value string, lasts time.Duration) *http.Cookie {
	return &http.Cookie{
		Name:     s.cookieName(name),
		Value:    value,
		Path:     "/",
		MaxAge:   int(lasts.Seconds()),
		HttpOnly: true,
		Secure:   s.https,
		SameSite: http.SameSiteLaxMode,
	}
}

// Browsers accept a name with __Host- only over HTTPS and only from this very host.
func (s *server) cookieName(name string) string {
	if s.https {
		return "__Host-" + name
	}
	return name
}

// token returns the value of a cookie, or an empty text.
func (s *server) token(r *http.Request, name string) string {
	cookie, err := r.Cookie(s.cookieName(name))
	if err != nil {
		return ""
	}
	return cookie.Value
}

// show fills a template. It writes nothing before the whole page is ready.
func show(w http.ResponseWriter, r *http.Request, status int, name string, data any) {
	var page bytes.Buffer
	if err := pages.ExecuteTemplate(&page, name, data); err != nil {
		failed(w, r, err)
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store") // notes are private
	w.WriteHeader(status)
	page.WriteTo(w)
}

func failed(w http.ResponseWriter, r *http.Request, err error) {
	slog.ErrorContext(r.Context(), "failed", "error", err)
	http.Error(w, "Something went wrong in Aimee.", http.StatusInternalServerError)
}
