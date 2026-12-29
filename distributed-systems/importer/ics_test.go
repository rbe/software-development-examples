package importer

import (
	"slices"
	"strings"
	"testing"
)

// event puts lines into a calendar with one event.
func event(lines ...string) string {
	return "BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\n" + strings.Join(lines, "\n") + "\nEND:VEVENT\nEND:VCALENDAR\n"
}

func TestICS(t *testing.T) {
	cases := []struct {
		name, text string
		want       []Note
	}{
		{"the typical file",
			event("DTSTART;TZID=Europe/Berlin:20260514T190000", "SUMMARY:Book club", "LOCATION:Vera's kitchen",
				"DESCRIPTION:Bring the book\\, and something", "  to eat."),
			[]Note{{"2026-05-14", "Book club", "Vera's kitchen\nBring the book, and something to eat."}}},
		{"a whole day", event("DTSTART;VALUE=DATE:20260514", "SUMMARY:Bins"), []Note{{"2026-05-14", "Bins", ""}}},
		{"a colon in the value", event("DTSTART:20260514T190000Z", "SUMMARY:Train: Lyon"), []Note{{"2026-05-14", "Train: Lyon", ""}}},
		{"cut inside a word", event("DTSTART:20260514", "SUMMARY:Bo", " ok club"), []Note{{"2026-05-14", "Book club", ""}}},
		{"backslashes", event("DTSTART:20260514", `SUMMARY:C:\\new\; old`, `DESCRIPTION:one\ntwo\Nthree`),
			[]Note{{"2026-05-14", `C:\new; old`, "one\ntwo\nthree"}}},
		{"an alarm inside", event("DTSTART:20260514", "SUMMARY:Dentist", "DESCRIPTION:Bring the X-ray.",
			"BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Reminder", "END:VALARM"),
			[]Note{{"2026-05-14", "Dentist", "Bring the X-ray."}}},
		{"from Windows", strings.ReplaceAll(event("DTSTART:20260514", "SUMMARY:Bo", " ok club"), "\n", "\r\n"),
			[]Note{{"2026-05-14", "Book club", ""}}},
		{"no events", "BEGIN:VCALENDAR\nEND:VCALENDAR\n", nil},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			got, err := ICS(c.text)
			if err != nil || !slices.Equal(got, c.want) {
				t.Errorf("\ngot  %+q, %v\nwant %+q", got, err, c.want)
			}
		})
	}
}

func TestICSRefuses(t *testing.T) {
	for name, text := range map[string]string{
		"no title":     event("DTSTART:20260514"),
		"no such day":  event("DTSTART:20260230", "SUMMARY:Bins"),
		"no day":       event("SUMMARY:Bins"),
		"another form": event("DTSTART:14 May", "SUMMARY:Bins"),
		"no end":       "BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20260514\nSUMMARY:Bins\nEND:VCALENDAR\n",
		"no first end": "BEGIN:VEVENT\nDTSTART:20260514\nSUMMARY:Bins\nBEGIN:VEVENT\nDTSTART:20260515\nSUMMARY:Tax\nEND:VEVENT\n",
	} {
		if got, err := ICS(text); err == nil || got != nil {
			t.Errorf("%s: got %+q, %v, want only an error", name, got, err)
		}
	}
}
