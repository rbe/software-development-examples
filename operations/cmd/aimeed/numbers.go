package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"os"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/measure"
	"example.org/aimee/trace"
)

// watched stands around everything that aimeed answers. It begins a trace, counts, and writes a line
// into the log. That line has the pattern of the address and not the address, which can name a note.
func watched(numbers *measure.Numbers, next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		r = r.WithContext(trace.Begin(r.Context()))
		answer := &answer{ResponseWriter: w, status: http.StatusOK}
		next.ServeHTTP(answer, r)

		took := time.Since(start)
		numbers.Add(measure.Requests, fmt.Sprintf(`route=%q,status="%d"`, r.Pattern, answer.status), 1)
		numbers.Took(measure.Seconds, took)
		if r.Pattern != "GET /health" { // every few seconds, and never interesting
			slog.InfoContext(r.Context(), "request", "route", r.Pattern, "status", answer.status, "ms", took.Milliseconds())
		}
	})
}

// answer remembers the status.
type answer struct {
	http.ResponseWriter
	status int
}

func (a *answer) WriteHeader(status int) {
	a.status = status
	a.ResponseWriter.WriteHeader(status)
}

// Unwrap lets http.ResponseController reach the real one, for api.TakeTime.
func (a *answer) Unwrap() http.ResponseWriter { return a.ResponseWriter }

// countedModel is a core.Model that says how long each step took and what it cost.
type countedModel struct {
	core.Model
	numbers *measure.Numbers
}

func (m countedModel) Answer(ctx context.Context, question string, notes []core.Note) (core.Draft, core.Cost, error) {
	start := time.Now()
	draft, cost, err := m.Model.Answer(ctx, question, notes)
	m.count(ctx, "answer", start, cost, err)
	if err != nil {
		m.numbers.Add(measure.Questions, `result="failed"`, 1)
	}
	return draft, cost, err
}

func (m countedModel) Query(ctx context.Context, question, today string) (string, core.Cost, error) {
	start := time.Now()
	query, cost, err := m.Model.Query(ctx, question, today)
	m.count(ctx, "query", start, cost, err)
	return query, cost, err
}

func (m countedModel) count(ctx context.Context, step string, start time.Time, cost core.Cost, err error) {
	m.numbers.Add(measure.Tokens, `kind="read"`, cost.Read)
	m.numbers.Add(measure.Tokens, `kind="written"`, cost.Written)
	slog.InfoContext(ctx, "model", "step", step, "ms", time.Since(start).Milliseconds(),
		"read", cost.Read, "written", cost.Written, "ok", err == nil)
}

// countedTally is a core.Tally that also counts how the questions end.
type countedTally struct {
	core.Tally
	numbers *measure.Numbers
}

func (t countedTally) Begin(day string, limit int) error {
	err := t.Tally.Begin(day, limit)
	if errors.Is(err, core.ErrEnough) {
		t.numbers.Add(measure.Questions, `result="over the limit"`, 1)
	}
	return err
}

func (t countedTally) End(day string, known bool, cost core.Cost) error {
	result := `result="unknown"`
	if known {
		result = `result="answered"`
	}
	t.numbers.Add(measure.Questions, result, 1)
	return t.Tally.End(day, known, cost)
}

// showNumbers answers on a port of its own, and only to programs on this computer or in this container.
// The program in front of aimeed cannot reach it, and so nobody on the Internet can.
func showNumbers(ctx context.Context, port string, numbers *measure.Numbers) error {
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	if err != nil {
		return err
	}
	server := &http.Server{ReadTimeout: 5 * time.Second, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/plain; version=0.0.4")
		numbers.Write(w)
	})}
	go server.Serve(listener)
	context.AfterFunc(ctx, func() { server.Close() })
	return nil
}

// printNumbers is "aimeed numbers": it asks the aimeed beside it, as askHealth does.
func printNumbers(port string) error {
	client := http.Client{Timeout: 5 * time.Second}
	answer, err := client.Get("http://127.0.0.1:" + port)
	if err != nil {
		return err
	}
	defer answer.Body.Close()
	_, err = io.Copy(os.Stdout, answer.Body)
	return err
}
