package remind

import (
	"testing"
	"time"
)

var birthday = Reminder{day("2026-06-12"), "2026-05-30-birthday.txt", "Birthday"}

func TestDue(t *testing.T) {
	dentist := Reminder{day("2026-07-20"), "2026-01-19-dentist.txt", "Dentist"}
	got := Due([]Reminder{dentist, birthday}, day("2026-06-01"), 14)
	if len(got) != 1 || got[0] != birthday {
		t.Errorf("14 days: got %v", got)
	}
	got = Due([]Reminder{dentist, birthday}, day("2026-06-01"), 60)
	if len(got) != 2 || got[0] != birthday {
		t.Errorf("60 days: got %v", got)
	}
}

func TestLine(t *testing.T) {
	want := "2026-06-12, in 11 days: Birthday (2026-05-30-birthday.txt)"
	if got := Line(birthday, day("2026-06-01").Add(20*time.Hour)); got != want {
		t.Errorf("got %q, want %q", got, want)
	}
}
