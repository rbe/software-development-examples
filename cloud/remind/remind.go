// Package remind finds dates in notes and says which of them come soon.
package remind

import "time"

// Reminder is one date in a note.
type Reminder struct {
	Day   time.Time // midnight in UTC
	Note  string    // the name of the note
	Title string
}
