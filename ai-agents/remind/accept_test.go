package remind

import (
	"slices"
	"testing"
	"time"
)

// These cases follow from the rules in tasks/. The agent does not get to see them.

func TestAcceptDates(t *testing.T) {
	for _, c := range []struct {
		rule, text, written string
		want                []string
	}{
		{"1, with a year", "12 June 2028", "2026-05-30", []string{"2028-06-12"}},
		{"1, English month only", "12 Juni", "2026-05-30", nil},
		{"2, the same day", "12 June", "2026-06-12", []string{"2026-06-12"}},
		{"2, a leap day", "29 February", "2026-05-30", []string{"2028-02-29"}},
		{"3", "30 February, 2026-02-30, 31 June 2026", "2026-01-01", nil},
		{"4", "Thursday, June, 2026", "2026-01-01", nil},
		{"5, once", "12 June, that is 2026-06-12", "2026-05-30", []string{"2026-06-12"}},
		{"5, sorted", "2026-12-24 and 2026-12-01", "2026-05-30", []string{"2026-12-01", "2026-12-24"}},
		{"6", "12026-07-20, 2026-07-201 and 112 June", "2026-05-30", nil},
	} {
		var got []string
		for _, day := range Dates(c.text, day(c.written)) {
			got = append(got, day.Format(time.DateOnly))
		}
		if !slices.Equal(got, c.want) {
			t.Errorf("rule %s: %q gives %v, want %v", c.rule, c.text, got, c.want)
		}
	}
}

func TestAcceptDue(t *testing.T) {
	a := Reminder{day("2026-06-12"), "a.txt", "A"}
	b := Reminder{day("2026-06-12"), "b.txt", "B"}
	early := Reminder{day("2026-06-01"), "z.txt", "Z"}
	past := Reminder{day("2026-05-31"), "c.txt", "C"}
	all := []Reminder{b, past, a, early}
	got := Due(all, day("2026-06-01").Add(20*time.Hour), 11)
	if want := []Reminder{early, a, b}; !slices.Equal(got, want) {
		t.Errorf("rules 1 to 3: got %v, want %v", got, want)
	}
	if !slices.Equal(all, []Reminder{b, past, a, early}) {
		t.Error("rule 4: the slice has another order now")
	}
}

func TestAcceptLine(t *testing.T) {
	evening := func(date string) time.Time { return day(date).Add(23 * time.Hour) }
	for date, want := range map[string]string{
		"2026-06-12": "2026-06-12, today: Birthday (2026-05-30-birthday.txt)",
		"2026-06-11": "2026-06-12, tomorrow: Birthday (2026-05-30-birthday.txt)",
	} {
		if got := Line(birthday, evening(date)); got != want {
			t.Errorf("rule 5: got %q, want %q", got, want)
		}
	}
}
