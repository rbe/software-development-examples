package sync

import "fmt"

// ID names a change: the time of a logical clock, and the device on which somebody made the change.
// No two changes have the same one.
type ID struct {
	Time   int    `json:"time"`
	Device string `json:"device"`
}

func (a ID) String() string { return fmt.Sprintf("%s-%d", a.Device, a.Time) }

// Before puts all changes in one order, the same on every device. If one change was made with
// knowledge of another, it comes later. For all others, the order is arbitrary.
func (a ID) Before(b ID) bool {
	if a.Time != b.Time {
		return a.Time < b.Time
	}
	return a.Device < b.Device
}

// Version says what is known in one state of a note: for each device, the time of its last change.
type Version map[string]int

// Includes says whether v knows everything that other knows.
func (v Version) Includes(other Version) bool {
	for device, time := range other {
		if v[device] < time {
			return false
		}
	}
	return true
}

// State says which text a note has, by the change that wrote it, and what is known in it.
type State struct {
	ID      ID      `json:"id"`
	Version Version `json:"version"`
}

// Covers says whether s makes other superfluous: it is the same state, or s knows more. Two devices
// can come to know the same and still have different texts. Then neither covers the other.
func (s State) Covers(other State) bool {
	return s.Version.Includes(other.Version) && (s.ID == other.ID || !other.Version.Includes(s.Version))
}

// With returns what both know together. It changes neither of the two.
func (v Version) With(other Version) Version {
	both := Version{}
	for device, time := range v {
		both[device] = time
	}
	for device, time := range other {
		both[device] = max(both[device], time)
	}
	return both
}
