package main

import (
	"fmt"
	"time"
)

// message is for a human.
type message struct {
	title, text string
	wake        bool
}

// desk decides what is said, and when: each fault once, and once that it is over.
type desk struct {
	send   func(message) error
	bad    map[string]int       // looks in a row
	said   map[string]time.Time // faults that were reported and are not over
	last   []look               // the newest ones, oldest first
	good   int                  // looks since the last report
	all    int
	report string // the day of the last one
}

func newDesk(send func(message) error) *desk {
	return &desk{send: send, bad: map[string]int{}, said: map[string]time.Time{}}
}

const (
	morning = 8 // o'clock. What wakes nobody is said between these hours
	evening = 20
)

// take judges one look. If a message cannot be sent, the next look tries again.
func (d *desk) take(now look) {
	before := now
	if len(d.last) > 0 {
		before = d.last[0]
	}
	d.last = append(d.last, now)
	d.last = d.last[max(0, len(d.last)-10):]
	d.all++
	if now.problem == "" {
		d.good++
	}
	hour := now.when.Hour()
	day := hour >= morning && hour < evening
	for _, rule := range rules {
		fault := rule.bad(before, now)
		since, said := d.said[rule.name]
		switch {
		case fault == "":
			d.bad[rule.name] = 0
			if said && d.send(message{"Over: " + rule.name, now.when.Sub(since).Round(time.Second).String() + " after the message", rule.wake}) == nil {
				delete(d.said, rule.name)
			}
			continue
		case !said:
			d.bad[rule.name]++
		}
		if !said && d.bad[rule.name] >= rule.looks && (rule.wake || day) &&
			d.send(message{rule.name, fault, rule.wake}) == nil {
			d.said[rule.name] = now.when
		}
	}
	// Every morning a sign of life. If it does not come, the alarm itself is broken.
	if today := now.when.Format("2006-01-02"); day && today != d.report {
		text := fmt.Sprintf("%d of %d looks were good, %d faults are open", d.good, d.all, len(d.said))
		if d.send(message{"The alarm works", text, false}) == nil {
			d.report, d.good, d.all = today, 0, 0
		}
	}
}
