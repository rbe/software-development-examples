package remind

import (
	"regexp"
	"slices"
	"time"
)

var (
	iso   = regexp.MustCompile(`\b\d{4}-\d{2}-\d{2}\b`)
	words = regexp.MustCompile(`\b(\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December))( \d{4})?\b`)
)

// Dates returns the days that a text names, sorted, each one once. A day without a year is
// the first one that is not before the day on which the text was written.
func Dates(text string, written time.Time) []time.Time {
	var days []time.Time
	for _, found := range iso.FindAllString(text, -1) {
		if day, err := time.Parse(time.DateOnly, found); err == nil {
			days = append(days, day)
		}
	}
	for _, found := range words.FindAllStringSubmatch(text, -1) {
		if day, exists := first(found[1], found[2], written); exists {
			days = append(days, day)
		}
	}
	slices.SortFunc(days, time.Time.Compare)
	return slices.Compact(days)
}

// first returns the day in its year, or else in the first year in which it exists and is not before written.
func first(day, year string, written time.Time) (time.Time, bool) {
	if year != "" {
		found, err := time.Parse("2 January 2006", day+year)
		return found, err == nil
	}
	today := time.Date(written.Year(), written.Month(), written.Day(), 0, 0, 0, 0, time.UTC)
	for next := written.Year(); next <= written.Year()+8; next++ { // a leap year comes within 8 years
		found, err := time.Parse("2 January 2006", day+time.Date(next, 1, 1, 0, 0, 0, 0, time.UTC).Format(" 2006"))
		if err == nil && !found.Before(today) {
			return found, true
		}
	}
	return time.Time{}, false
}
