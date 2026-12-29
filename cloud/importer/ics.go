package importer

import (
	"errors"
	"fmt"
	"strings"
	"time"
)

// ICS reads a calendar and returns one note for each event.
func ICS(text string) ([]Note, error) {
	var notes []Note
	var event map[string]string // nil outside of an event
	inside := ""                // a part of the event, such as an alarm
	for _, line := range unfold(text) {
		name, value := property(line)
		switch {
		case line == "BEGIN:VEVENT":
			if event != nil {
				return nil, errors.New("an event begins before the last one has ended")
			}
			event = map[string]string{}
		case event == nil:
			// Everything outside of an event is ignored.
		case line == "END:VEVENT":
			note, err := noteOf(event)
			if err != nil {
				return nil, err
			}
			notes = append(notes, note)
			event = nil
		case inside != "":
			if name == "END" && value == inside {
				inside = ""
			}
		case name == "BEGIN":
			inside = value
		default:
			event[name] = value
		}
	}
	if event != nil {
		return nil, errors.New("the last event has no END:VEVENT")
	}
	return notes, nil
}

// noteOf turns the properties of one event into a note.
func noteOf(event map[string]string) (Note, error) {
	title := unescape(event["SUMMARY"])
	if title == "" {
		return Note{}, errors.New("an event has no SUMMARY")
	}
	start := event["DTSTART"]
	day, err := time.Parse("20060102", start[:min(8, len(start))])
	if err != nil {
		return Note{}, fmt.Errorf("event %q: %q does not begin with a day like 20260514", title, start)
	}
	var parts []string
	for _, name := range []string{"LOCATION", "DESCRIPTION"} {
		if value := unescape(event[name]); value != "" {
			parts = append(parts, value)
		}
	}
	return Note{Date: day.Format("2006-01-02"), Title: title, Text: strings.Join(parts, "\n")}, nil
}

// unfold returns the lines of a calendar. A line that begins with a space or
// a tab continues the one before it.
func unfold(text string) []string {
	text = strings.ReplaceAll(text, "\r\n", "\n")
	text = strings.NewReplacer("\n ", "", "\n\t", "").Replace(text)
	return strings.Split(text, "\n")
}

// property takes a line such as DTSTART;VALUE=DATE:20260514 apart.
func property(line string) (name, value string) {
	front, value, _ := strings.Cut(line, ":")
	name, _, _ = strings.Cut(front, ";")
	return strings.ToUpper(name), value
}

func unescape(value string) string {
	var result strings.Builder
	for i := 0; i < len(value); i++ {
		if value[i] == '\\' {
			if i+1 < len(value) {
				next := value[i+1]
				switch next {
				case ',':
					result.WriteRune(',')
				case ';':
					result.WriteRune(';')
				case 'n':
					result.WriteRune('\n')
				case 'N':
					result.WriteRune('\n')
				case '\\':
					result.WriteRune('\\')
				default:
					result.WriteRune('\\')
					result.WriteByte(next)
				}
				i++
			} else {
				result.WriteRune('\\')
			}
		} else {
			result.WriteByte(value[i])
		}
	}
	return result.String()
}
