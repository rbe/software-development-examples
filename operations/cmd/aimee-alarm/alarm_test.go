package main

import (
	"errors"
	"net/http"
	"net/http/httptest"
	"slices"
	"testing"
	"time"
)

// play gives a desk one look every 30 seconds, from this hour on, and returns the titles of its messages.
func play(hour int, looks int, change func(i int, l *look)) []string {
	var titles []string
	desk := newDesk(func(m message) error { titles = append(titles, m.title); return nil })
	desk.report = "2026-12-29" // no sign of life in between
	start := time.Date(2026, 12, 29, hour, 0, 0, 0, time.UTC)
	for i := range looks {
		now := look{when: start.Add(time.Duration(i) * 30 * time.Second), copied: start, ends: start.AddDate(0, 0, 60),
			numbers: map[string]float64{"aimee_disk_free_ratio": 0.5, `aimee_requests_total{route="POST /new",status="500"}`: 7}}
		change(i, &now)
		desk.take(now)
	}
	return titles
}

func TestRules(t *testing.T) {
	const failed, limit = `aimee_requests_total{route="POST /new",status="500"}`, `aimee_questions_total{result="over the limit"}`
	for _, c := range []struct {
		what   string
		hour   int
		change func(i int, l *look)
		want   []string
	}{
		{"all is well", 12, func(int, *look) {}, nil},
		{"two bad looks wake nobody", 3, func(i int, l *look) {
			if i == 5 || i == 6 {
				l.problem = "status 502"
			}
		}, nil},
		{"an outage is said once, and that it is over", 3, func(i int, l *look) {
			if i >= 5 && i < 25 {
				l.problem = "status 502"
			}
		}, []string{"Aimee does not answer", "Over: Aimee does not answer"}},
		{"failed requests, although all looks are good", 3, func(i int, l *look) {
			if i >= 5 {
				l.numbers[failed] = 10
			}
		}, []string{"Requests fail", "Over: Requests fail"}},
		{"a single one can wait until the day", 3, func(i int, l *look) {
			if i >= 5 {
				l.numbers[failed] = 2
			}
		}, nil},
		{"but then it is said", 12, func(i int, l *look) {
			if i >= 5 {
				l.numbers[failed] = 1
			}
		}, []string{"A request failed", "Over: A request failed"}},
		{"a restart, after which the counters begin again", 3, func(i int, l *look) {
			if i >= 5 {
				l.numbers[failed] = 1
			}
		}, nil},
		{"a full disk at night can wait", 3, func(_ int, l *look) { l.numbers["aimee_disk_free_ratio"] = 0.05 }, nil},
		{"a full disk by day", 12, func(_ int, l *look) { l.numbers["aimee_disk_free_ratio"] = 0.05 }, []string{"The disk is nearly full"}},
		{"no numbers", 12, func(_ int, l *look) { l.numbers = nil }, []string{"No numbers from the server"}},
		{"an old certificate", 12, func(_ int, l *look) { l.ends = l.when.AddDate(0, 0, 9) }, []string{"The certificate ends"}},
		{"an old copy", 12, func(_ int, l *look) { l.copied = l.when.Add(-27 * time.Hour) }, []string{"No fresh copy"}},
		{"the limit", 12, func(i int, l *look) {
			if i >= 5 {
				l.numbers[limit] = 1
			}
		}, []string{"No more questions today", "Over: No more questions today"}},
	} {
		if got := play(c.hour, 40, c.change); !slices.Equal(got, c.want) {
			t.Errorf("%s: %q, want %q", c.what, got, c.want)
		}
	}
}

func TestAMessageThatIsNotSentIsTriedAgain(t *testing.T) {
	tries := 0
	desk := newDesk(func(m message) error {
		tries++
		if tries < 3 {
			return errors.New("no network")
		}
		return nil
	})
	night := time.Date(2026, 12, 29, 3, 0, 0, 0, time.UTC)
	for i := range 20 {
		desk.take(look{when: night.Add(time.Duration(i) * time.Minute), problem: "status 502", copied: night})
	}
	if tries != 3 {
		t.Errorf("%d tries", tries)
	}
}

func TestASignOfLifeEveryMorning(t *testing.T) {
	var got []message
	desk := newDesk(func(m message) error { got = append(got, m); return nil })
	start := time.Date(2026, 12, 29, 7, 0, 0, 0, time.UTC)
	for i := range 48 {
		now := start.Add(time.Duration(i) * time.Hour)
		desk.take(look{when: now, copied: now, numbers: map[string]float64{}})
	}
	if len(got) != 2 || got[1] != (message{"The alarm works", "24 of 24 looks were good, 0 faults are open", false}) {
		t.Errorf("%v", got)
	}
}

func TestVisit(t *testing.T) {
	text, status := `{"well":true}`, 200
	aimee := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(status)
		w.Write([]byte(text))
	}))
	defer aimee.Close()
	if ends, problem := visit(t.Context(), aimee.Client(), aimee.URL); problem != "" || ends.Before(time.Now()) {
		t.Errorf("%v %s", ends, problem)
	}
	text, status = "Bad Gateway", 502
	if _, problem := visit(t.Context(), aimee.Client(), aimee.URL); problem != "status 502" {
		t.Error(problem)
	}
	aimee.Close()
	if _, problem := visit(t.Context(), aimee.Client(), aimee.URL); problem == "" {
		t.Error("nobody there, and no problem")
	}
}

func TestParse(t *testing.T) {
	got := parse("# TYPE x counter\nx{result=\"over the limit\"} 2\ny 1.5\nnonsense\n")
	if len(got) != 2 || got[`x{result="over the limit"}`] != 2 || got["y"] != 1.5 {
		t.Errorf("%v", got)
	}
}
