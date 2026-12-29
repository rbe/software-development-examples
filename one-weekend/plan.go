// bread says when each step of a bread begins, so that it is ready at a chosen time.
package main

import (
	"errors"
	"fmt"
	"strconv"
	"strings"
	"time"
)

// Step is something to do, and how many minutes it takes until the next one.
type Step struct {
	Minutes int
	Text    string
}

// Event is a step with the time at which it begins.
type Event struct {
	Start time.Time
	Text  string
}

const (
	mostMinutes = 2 * 24 * 60
	longestText = 60 // bytes
)

// ReadSteps returns the steps in a text with one of them in each line, like "300 Mix the dough".
func ReadSteps(text string) ([]Step, error) {
	var steps []Step
	for number, line := range strings.Split(text, "\n") {
		line = strings.TrimSpace(line)
		if line == "" {
			continue
		}
		first, rest, _ := strings.Cut(line, " ")
		minutes, err := strconv.Atoi(first)
		rest = strings.TrimSpace(rest)
		switch {
		case err != nil || minutes < 1 || minutes > mostMinutes:
			return nil, fmt.Errorf("line %d: %q is not a number of minutes from 1 to %d", number+1, first, mostMinutes)
		case rest == "" || len(rest) > longestText:
			return nil, fmt.Errorf("line %d: the text must have 1 to %d bytes", number+1, longestText)
		}
		steps = append(steps, Step{minutes, rest})
	}
	if len(steps) == 0 {
		return nil, errors.New("there is no step")
	}
	return steps, nil
}

// Plan returns the start of each step, so that the last one ends at ready.
func Plan(ready time.Time, steps []Step) []Event {
	events := make([]Event, len(steps))
	for i := len(steps) - 1; i >= 0; i-- {
		ready = ready.Add(-time.Duration(steps[i].Minutes) * time.Minute)
		events[i] = Event{ready, steps[i].Text}
	}
	return events
}
