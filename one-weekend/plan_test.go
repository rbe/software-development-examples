package main

import (
	"os"
	"strings"
	"testing"
	"time"
)

// at returns a time like "2027-03-07 08:00" in Berlin.
func at(t *testing.T, text string) time.Time {
	t.Helper()
	zone, err := time.LoadLocation("Europe/Berlin")
	if err != nil {
		t.Fatal(err)
	}
	result, err := time.ParseInLocation("2006-01-02 15:04", text, zone)
	if err != nil {
		t.Fatal(err)
	}
	return result
}

var threeSteps = []Step{{300, "Mix"}, {45, "Heat"}, {60, "Cool"}}

func TestPlan(t *testing.T) {
	for name, c := range map[string]struct{ ready, want string }{
		"an ordinary Sunday":  {"2027-03-07 08:00", "Sun 01:15, Sun 06:15, Sun 07:00"},
		"clocks go forward":   {"2027-03-28 08:00", "Sun 00:15, Sun 06:15, Sun 07:00"},
		"clocks go back":      {"2027-10-31 08:00", "Sun 02:15, Sun 06:15, Sun 07:00"},
		"across the new year": {"2028-01-01 05:00", "Fri 22:15, Sat 03:15, Sat 04:00"},
	} {
		var starts []string
		for _, event := range Plan(at(t, c.ready), threeSteps) {
			starts = append(starts, event.Start.Format("Mon 15:04"))
		}
		if got := strings.Join(starts, ", "); got != c.want {
			t.Errorf("%s: got %s, want %s", name, got, c.want)
		}
	}
}

func TestPlanWithoutSteps(t *testing.T) {
	if got := Plan(at(t, "2027-03-07 08:00"), nil); len(got) != 0 {
		t.Errorf("got %v, want nothing", got)
	}
}

func TestReadSteps(t *testing.T) {
	steps, err := ReadSteps("300 Mix the dough\r\n\n2880 " + strings.Repeat("x", 60) + "\n")
	if err != nil || len(steps) != 2 || steps[0] != (Step{300, "Mix the dough"}) || steps[1].Minutes != 2880 {
		t.Errorf("got %v, %v", steps, err)
	}
	for text, line := range map[string]string{
		"":                              "",
		"300 Mix\nten Heat":             "line 2",
		"0 Mix":                         "line 1",
		"2881 Mix":                      "line 1",
		"-5 Mix":                        "line 1",
		"300":                           "line 1",
		"300 Mix\n\n60  ":               "line 3",
		"60 " + strings.Repeat("x", 61): "line 1",
	} {
		if steps, err := ReadSteps(text); err == nil || !strings.Contains(err.Error(), line) {
			t.Errorf("%q: got %v, %v", text, steps, err)
		}
	}
}

func TestTheRealSteps(t *testing.T) {
	text, err := os.ReadFile("bread.txt")
	if err != nil {
		t.Fatal(err)
	}
	steps, err := ReadSteps(string(text))
	if err != nil || len(steps) != 6 {
		t.Fatalf("got %v, %v", steps, err)
	}
	// 2015 minutes are 33 hours and 35 minutes.
	if got := Plan(at(t, "2027-03-07 08:00"), steps)[0].Start.Format("Mon 15:04"); got != "Fri 22:25" {
		t.Errorf("the first step is at %s, want Fri 22:25", got)
	}
}
