package main

import (
	"fmt"
	"strings"
	"time"
)

// look is what one look at Aimee has shown.
type look struct {
	when    time.Time
	problem string             // what a visitor gets in place of an answer, or ""
	ends    time.Time          // of the certificate
	numbers map[string]float64 // nil if they did not come
	copied  time.Time          // when the newest copy was made
}

// rule says what is worth a message. Every rule needs a line in docs/alarms.md: what to do then.
type rule struct {
	name  string
	wake  bool                          // at any hour. The others wait for the day
	looks int                           // so many bad looks in a row
	bad   func(before, now look) string // what is wrong, or "". before is ten looks older
}

var rules = []rule{
	{"Aimee does not answer", true, 3, func(_, now look) string { return now.problem }},
	{"Requests fail", true, 1, func(before, now look) string { return failed(before, now, 3) }},
	{"A request failed", false, 1, func(before, now look) string { return failed(before, now, 1) }},
	{"No numbers from the server", false, 5, func(_, now look) string {
		return when(now.numbers == nil && now.problem == "", "the command in AIMEE_NUMBERS fails")
	}},
	{"The disk is nearly full", false, 1, func(_, now look) string {
		free, known := now.numbers["aimee_disk_free_ratio"]
		return when(known && free < 0.1, fmt.Sprintf("%.0f percent are free", 100*free))
	}},
	{"The certificate ends", false, 1, func(_, now look) string {
		days := int(now.ends.Sub(now.when).Hours() / 24)
		return when(!now.ends.IsZero() && days < 14, fmt.Sprintf("in %d days", days))
	}},
	{"No fresh copy", false, 1, func(_, now look) string {
		if now.copied.IsZero() {
			return "there is none"
		}
		return when(now.when.Sub(now.copied) > 26*time.Hour, "the newest is from "+now.copied.Format("2006-01-02 15:04"))
	}},
	{"No more questions today", false, 1, func(before, now look) string {
		return when(grown(before, now, "aimee_questions_total", "over the limit") > 0, "the limit for the day is reached")
	}},
}

// failed counts the answers with a status from 500 in the last ten looks, whatever the reason was.
func failed(before, now look, least float64) string {
	number := grown(before, now, "aimee_requests_total", `status="5`)
	return when(number >= least, fmt.Sprintf("in the last ten looks: %g", number))
}

func when(bad bool, text string) string {
	if bad {
		return text
	}
	return ""
}

// grown says how much the counters with this name and this part of a label have grown between two looks.
// After a restart of aimeed they begin at 0 again.
func grown(before, now look, name, label string) float64 {
	if before.numbers == nil {
		return 0
	}
	sum := 0.0
	for line, value := range now.numbers {
		if strings.HasPrefix(line, name+"{") && strings.Contains(line, label) {
			if old := before.numbers[line]; old <= value {
				value -= old
			}
			sum += value
		}
	}
	return sum
}
