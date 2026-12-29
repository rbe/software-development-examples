package remind

import (
	"fmt"
	"sort"
	"time"
)

// Due returns the reminders whose Day is from today to days days later, both included.
// They are sorted by Day, and on the same day by Note.
// The slice all stays as it is, in its order too.
func Due(all []Reminder, today time.Time, days int) []Reminder {
	if days < 0 {
		return nil
	}

	// Calculate the end date (today + days days)
	todayDate := time.Date(today.Year(), today.Month(), today.Day(), 0, 0, 0, 0, time.UTC)
	endDate := todayDate.AddDate(0, 0, days)

	// Filter reminders within the date range
	var result []Reminder
	for _, r := range all {
		if !r.Day.Before(todayDate) && !r.Day.After(endDate) {
			result = append(result, r)
		}
	}

	// Sort by Day, then by Note
	sort.Slice(result, func(i, j int) bool {
		if result[i].Day != result[j].Day {
			return result[i].Day.Before(result[j].Day)
		}
		return result[i].Note < result[j].Note
	})

	return result
}

// Line returns the day, how far away it is, the title and the note.
func Line(r Reminder, today time.Time) string {
	day := r.Day.Format("2006-01-02")
	todayDate := time.Date(today.Year(), today.Month(), today.Day(), 0, 0, 0, 0, time.UTC)
	diff := int(r.Day.Sub(todayDate).Hours() / 24)

	var prefix string
	switch {
	case diff == 0:
		prefix = "today"
	case diff == 1:
		prefix = "tomorrow"
	default:
		prefix = fmt.Sprintf("in %d days", diff)
	}

	return fmt.Sprintf("%s, %s: %s (%s)", day, prefix, r.Title, r.Note)
}
