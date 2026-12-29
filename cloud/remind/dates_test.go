package remind

import (
	"slices"
	"testing"
	"time"
)

func TestDates(t *testing.T) {
	for _, c := range []struct {
		text, written string
		want          []string
	}{
		{"Emil turns seven on 12 June.", "2026-05-30", []string{"2026-06-12"}},
		{"Emil turns seven on 12 June.", "2026-07-01", []string{"2027-06-12"}},
		{"Next appointment on 2026-07-20 at 9:30.", "2026-01-19", []string{"2026-07-20"}},
		{"The passport expires in October 2026.", "2026-03-09", nil},
		{"3 May 2027, and before that 2026-12-01", "2026-03-09", []string{"2026-12-01", "2027-05-03"}},
	} {
		var got []string
		for _, day := range Dates(c.text, day(c.written)) {
			got = append(got, day.Format(time.DateOnly))
		}
		if !slices.Equal(got, c.want) {
			t.Errorf("%q, written %s: got %v, want %v", c.text, c.written, got, c.want)
		}
	}
}
