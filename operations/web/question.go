package web

import (
	"errors"
	"net/http"

	"example.org/aimee/api"
	"example.org/aimee/core"
	"example.org/aimee/login"
	"example.org/aimee/query"
)

// answer is what the page with an answer may show.
type answer struct {
	Title, User, Question, Message string
	Wrong                          bool
	Reply                          core.Reply
}

func (s *server) question(w http.ResponseWriter, r *http.Request, user login.User) {
	show(w, r, http.StatusOK, "question.html", answer{Title: "Ask", User: user.Name})
}

// reply answers a question. It comes in a form and not in the address, which browsers and logs keep.
func (s *server) reply(w http.ResponseWriter, r *http.Request, user login.User) {
	r.Body = http.MaxBytesReader(w, r.Body, maxForm)
	if err := r.ParseForm(); err != nil {
		http.Error(w, "The form is too large or damaged.", http.StatusBadRequest)
		return
	}
	a := answer{Title: "Ask", User: user.Name, Question: r.PostForm.Get("question")}
	api.TakeTime(w)
	reply, err := s.aimee.Ask(r.Context(), core.Owner(user.ID), a.Question)
	var mistake *query.Error
	if errors.As(err, &mistake) {
		a.Message, a.Wrong = mistake.Message, true
		show(w, r, http.StatusBadRequest, "question.html", a)
		return
	}
	status, text := api.Excuse(r.Context(), err)
	if status == http.StatusInternalServerError {
		failed(w, r, err)
		return
	}
	a.Reply, a.Message, a.Wrong = reply, reply.Answer, err != nil
	if err != nil {
		a.Message = "Sorry, " + text + "."
	}
	show(w, r, status, "question.html", a)
}
