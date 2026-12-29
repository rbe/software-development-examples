package main

import (
	_ "embed"
	"html/template"
	"io"
	"net/http"
	"time"
)

//go:embed page.html
var pageText string

var page = template.Must(template.New("page").Parse(pageText))

// field is the form in which a browser sends a day and a time.
const field = "2006-01-02T15:04"

// day is the form in which the page shows a day and a time.
const day = "Monday, 2 January, 15:04"

const problem = "I cannot read this. Please choose a day and time, for example 7 March 2027, 08:00."

// NewPage returns the page for these steps. All times are meant in zone.
func NewPage(steps []Step, zone *time.Location, clock func() time.Time) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /{$}", func(w http.ResponseWriter, r *http.Request) {
		view := struct {
			Ready, Problem string
			Events         []Event
		}{Ready: nextSunday(clock().In(zone)).Format(field)}
		if r.URL.Query().Has("ready") {
			ready, err := time.ParseInLocation(field, r.URL.Query().Get("ready"), zone)
			if err != nil {
				view.Problem = problem
				w.WriteHeader(http.StatusBadRequest)
			} else {
				view.Ready, view.Events = ready.Format(field), Plan(ready, steps)
				if late := clock().Sub(view.Events[0].Start); late > 0 {
					earliest := ready.Add(late + time.Minute - time.Nanosecond) // the next full minute
					view.Problem = "The first step should have begun already. The earliest is " + earliest.Format(day) + "."
				}
			}
		}
		page.Execute(w, view)
	})
	mux.HandleFunc("GET /bread.ics", func(w http.ResponseWriter, r *http.Request) {
		ready, err := time.ParseInLocation(field, r.URL.Query().Get("ready"), zone)
		if err != nil {
			http.Error(w, problem, http.StatusBadRequest)
			return
		}
		w.Header().Set("Content-Type", "text/calendar; charset=utf-8")
		io.WriteString(w, Calendar(Plan(ready, steps), clock()))
	})
	return mux
}

// nextSunday returns the first Sunday, 8:00, after now.
func nextSunday(now time.Time) time.Time {
	day := now.Day() + (7-int(now.Weekday()))%7
	sunday := time.Date(now.Year(), now.Month(), day, 8, 0, 0, 0, now.Location())
	if !sunday.After(now) {
		sunday = sunday.AddDate(0, 0, 7)
	}
	return sunday
}
