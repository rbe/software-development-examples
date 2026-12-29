package main

import (
	"regexp"
	"strings"
	"testing"
)

func TestCalendar(t *testing.T) {
	events := Plan(at(t, "2027-03-07 08:00"), []Step{{45, "Heat the oven, not too early"}, {60, "Cool"}})
	got := Calendar(events, at(t, "2027-03-01 12:00"))
	if !strings.HasPrefix(got, "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n") || !strings.HasSuffix(got, "END:VCALENDAR\r\n") {
		t.Errorf("no calendar: %q", got)
	}
	if strings.Count(got, "\n") != strings.Count(got, "\r\n") {
		t.Error("a line does not end with \\r\\n")
	}
	for line, count := range map[string]int{
		"BEGIN:VEVENT": 2, "BEGIN:VALARM": 2, "DTSTAMP:20270301T110000Z": 2,
		"DTSTART:20270307T051500Z": 1, "DTSTART:20270307T060000Z": 1,
		"SUMMARY:Heat the oven\\, not too early": 1, "SUMMARY:Cool": 1,
	} {
		if found := strings.Count(got, line+"\r\n"); found != count {
			t.Errorf("%s: %d times, want %d", line, found, count)
		}
	}
}

func TestUIDs(t *testing.T) {
	uid := regexp.MustCompile(`UID:(\S+)`)
	uids := func(ready string) string {
		var all []string
		for _, found := range uid.FindAllStringSubmatch(Calendar(Plan(at(t, ready), threeSteps), at(t, "2027-03-01 12:00")), -1) {
			all = append(all, found[1])
		}
		return strings.Join(all, " ")
	}
	sunday := uids("2027-03-07 08:00")
	if again := uids("2027-03-07 08:00"); again != sunday {
		t.Errorf("the same plan has other UIDs: %s and %s", sunday, again)
	}
	seen := map[string]bool{}
	for _, one := range strings.Fields(sunday + " " + uids("2027-03-14 08:00")) {
		if seen[one] {
			t.Errorf("%s occurs twice", one)
		}
		seen[one] = true
	}
	if len(seen) != 6 {
		t.Errorf("%d different UIDs, want 6", len(seen))
	}
}
