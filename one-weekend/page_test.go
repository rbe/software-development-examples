package main

import (
	"net/http/httptest"
	"regexp"
	"strings"
	"testing"
	"time"
)

// get asks a page on Monday, 1 March 2027, at noon in Berlin.
func get(t *testing.T, address string) (int, string, string) {
	t.Helper()
	now := at(t, "2027-03-01 12:00")
	page := NewPage(threeSteps, now.Location(), func() time.Time { return now.UTC() })
	answer := httptest.NewRecorder()
	page.ServeHTTP(answer, httptest.NewRequest("GET", address, nil))
	return answer.Code, answer.Header().Get("Content-Type"), answer.Body.String()
}

func TestPages(t *testing.T) {
	for address, want := range map[string]struct {
		status int
		parts  []string
	}{
		"/":                                 {200, []string{`value="2027-03-07T08:00"`}},
		"/?ready=2027-03-14T08:00":          {200, []string{`value="2027-03-14T08:00"`, "Sunday, 14 March, 01:15", "Mix", "06:15", "07:00"}},
		"/?ready=soon":                      {400, []string{"day and time"}},
		"/bread.ics?ready=soon":             {400, []string{"day and time"}},
		"/bread.ics":                        {400, nil},
		"/bread.ics?ready=2027-03-14T08:00": {200, []string{"DTSTART:20270314T001500Z", "DTSTAMP:20270301T110000Z"}},
		"/favicon.ico":                      {404, nil},
	} {
		status, _, text := get(t, address)
		if status != want.status {
			t.Errorf("%s: status %d, want %d", address, status, want.status)
		}
		for _, part := range want.parts {
			if !strings.Contains(text, part) {
				t.Errorf("%s: %q is missing in\n%s", address, part, text)
			}
		}
	}
}

func TestWhatComesOut(t *testing.T) {
	_, _, text := get(t, "/?ready=2027-03-14T08:00")
	link := regexp.MustCompile(`href="([^"]+)"`).FindStringSubmatch(text)
	if link == nil {
		t.Fatal("the page has no link to the calendar")
	}
	if _, kind, _ := get(t, link[1]); !strings.HasPrefix(kind, "text/calendar") {
		t.Errorf("the calendar is served as %s", kind)
	}
	if _, _, text := get(t, "/?ready=%22%3E%3Cscript%3E"); strings.Contains(text, "<script>") {
		t.Errorf("foreign text gets into the page:\n%s", text)
	}
}

func TestNextSunday(t *testing.T) {
	for now, want := range map[string]string{
		"2027-03-01 12:00": "2027-03-07 08:00",
		"2027-03-06 23:30": "2027-03-07 08:00",
		"2027-03-07 07:59": "2027-03-07 08:00",
		"2027-03-07 08:00": "2027-03-14 08:00",
		"2027-03-21 09:00": "2027-03-28 08:00",
	} {
		if got := nextSunday(at(t, now)); !got.Equal(at(t, want)) {
			t.Errorf("after %s comes %s, want %s", now, got, want)
		}
	}
}

func TestTooLate(t *testing.T) {
	// It is Monday noon, and the three steps take 6 hours and 45 minutes.
	for ready, want := range map[string]bool{"2027-03-01T18:44": true, "2027-03-01T18:45": false} {
		_, _, text := get(t, "/?ready="+ready)
		if got := strings.Contains(text, "The earliest is Monday, 1 March, 18:45"); got != want {
			t.Errorf("%s: too late is %v, want %v", ready, got, want)
		}
		if !strings.Contains(text, "Heat") {
			t.Errorf("%s: the steps are missing", ready)
		}
	}
}
