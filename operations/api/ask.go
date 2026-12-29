package api

import (
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"mime"
	"net/http"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/query"
)

// Reply is a core.Reply in JSON. With an Error, only the notes are of use.
type Reply struct {
	Known   bool     `json:"known"`
	Answer  string   `json:"answer"`
	Sources []Source `json:"sources"`
	Given   []string `json:"given"`
	Query   string   `json:"query,omitempty"`
	Error   string   `json:"error,omitempty"`
}

// Source is a core.Proof in JSON.
type Source struct {
	Name  string `json:"name"`
	Title string `json:"title"`
	Quote string `json:"quote"`
}

func (s server) ask(w http.ResponseWriter, r *http.Request) {
	if kind, _, _ := mime.ParseMediaType(r.Header.Get("Content-Type")); kind != "application/json" {
		send(w, http.StatusUnsupportedMediaType, Problem{Error: "send the question as application/json"})
		return
	}
	var body struct{ Question string }
	if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, maxBody)).Decode(&body); err != nil {
		send(w, http.StatusBadRequest, Problem{Error: "needed: JSON with a question"})
		return
	}
	TakeTime(w)
	found, err := s.aimee.Ask(r.Context(), ownerOf(r), body.Question)
	var mistake *query.Error
	if errors.As(err, &mistake) {
		send(w, http.StatusBadRequest, Problem{mistake.Message, mistake.Position})
		return
	}
	status, text := Excuse(r.Context(), err)
	if status == http.StatusInternalServerError {
		failed(w, r, err)
		return
	}
	reply := Reply{Known: found.Known, Answer: found.Answer, Sources: []Source{}, Given: []string{}, Query: found.Query, Error: text}
	for _, proof := range found.Sources {
		reply.Sources = append(reply.Sources, Source(proof))
	}
	for _, note := range found.Given {
		reply.Given = append(reply.Given, note.Name)
	}
	send(w, status, reply)
}

// Excuse turns an error of core.Ask into a status and a text for the person who asked.
func Excuse(ctx context.Context, err error) (int, string) {
	switch {
	case err == nil:
		return http.StatusOK, ""
	case errors.Is(err, core.ErrNoModel):
		slog.WarnContext(ctx, "no model", "error", err)
		return http.StatusServiceUnavailable, core.ErrNoModel.Error()
	case errors.Is(err, core.ErrEnough):
		return http.StatusTooManyRequests, core.ErrEnough.Error()
	}
	return http.StatusInternalServerError, ""
}

// TakeTime gives this one answer more time than Serve allows for the others.
func TakeTime(w http.ResponseWriter) {
	end := time.Now().Add(90 * time.Second)
	if err := http.NewResponseController(w).SetWriteDeadline(end); err != nil {
		slog.Warn("no more time for an answer", "error", err)
	}
}
