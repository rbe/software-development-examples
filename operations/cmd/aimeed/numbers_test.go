package main

import (
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"example.org/aimee/chat/standin"
	"example.org/aimee/core"
	"example.org/aimee/measure"
	"example.org/aimee/trace"
)

func record(t *testing.T) *strings.Builder {
	var text strings.Builder
	old := slog.Default()
	slog.SetDefault(slog.New(trace.Log(slog.NewTextHandler(&text, nil))))
	t.Cleanup(func() { slog.SetDefault(old) })
	return &text
}

func TestNeitherLogNorNumbersNameANote(t *testing.T) {
	log, numbers := record(t), measure.New()
	mux := http.NewServeMux()
	mux.HandleFunc("GET /note/{name}", func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(500) })
	request := httptest.NewRequest("GET", "/note/neighbor.txt?q=bakery", nil)
	watched(numbers, mux).ServeHTTP(httptest.NewRecorder(), request)
	numbers.Write(log)
	for _, private := range []string{"neighbor", "bakery"} {
		if strings.Contains(log.String(), private) {
			t.Errorf("%q stands in: %s", private, log.String())
		}
	}
	for _, wanted := range []string{`route="GET /note/{name}" status=500`, `aimee_requests_total{route="GET /note/{name}",status="500"} 1`, " trace="} {
		if !strings.Contains(log.String(), wanted) {
			t.Errorf("%q is missing in: %s", wanted, log.String())
		}
	}
}

// tally allows as many questions as its value.
type tally int

func (t *tally) Begin(string, int) error {
	if *t--; *t < 0 {
		return core.ErrEnough
	}
	return nil
}
func (*tally) End(string, bool, core.Cost) error { return nil }

func TestQuestionsAreCountedByResult(t *testing.T) {
	log, numbers := record(t), measure.New()
	model, allowed := &standin.Model{}, tally(3)
	for i := range 4 {
		model.Down = i == 2
		tally := countedTally{&allowed, numbers}
		if tally.Begin("", 0) != nil {
			continue
		}
		if _, cost, err := (countedModel{model, numbers}).Answer(t.Context(), "Where is the secret ladder?", nil); err == nil {
			tally.End("", i == 0, cost)
		}
	}
	numbers.Write(log)
	for _, line := range []string{`{result="answered"} 1`, `{result="unknown"} 1`, `{result="failed"} 1`, `{result="over the limit"} 1`,
		`aimee_tokens_total{kind="read"} 200`, "msg=model step=answer"} {
		if !strings.Contains(log.String(), line) {
			t.Errorf("%q is missing in:\n%s", line, log.String())
		}
	}
	if strings.Contains(log.String(), "ladder") {
		t.Error("a question stands in the log")
	}
}
