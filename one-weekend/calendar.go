package main

import (
	"fmt"
	"strings"
	"time"
)

// utc is the form of a time in a calendar file.
const utc = "20060102T150405Z"

// Calendar returns the events as a file for a calendar, each with an alarm at its start.
func Calendar(events []Event, now time.Time) string {
	lines := []string{"BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//example.org//bread//EN"}
	for i, event := range events {
		start, text := event.Start.UTC().Format(utc), escape(event.Text)
		lines = append(lines,
			"BEGIN:VEVENT",
			fmt.Sprintf("UID:%s-%d@bread.example.org", start, i+1),
			"DTSTAMP:"+now.UTC().Format(utc),
			"DTSTART:"+start,
			"SUMMARY:"+text,
			"BEGIN:VALARM",
			"ACTION:DISPLAY",
			"TRIGGER:PT0S",
			"DESCRIPTION:"+text,
			"END:VALARM",
			"END:VEVENT")
	}
	return strings.Join(append(lines, "END:VCALENDAR"), "\r\n") + "\r\n"
}

// escape puts a backslash in front of the characters that have a meaning in a calendar file.
func escape(text string) string {
	return strings.NewReplacer(`\`, `\\`, ",", `\,`, ";", `\;`).Replace(text)
}
