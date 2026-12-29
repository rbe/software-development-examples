package query

import "time"

// DateOf returns the date at the start of a file name, or "".
func DateOf(name string) string {
	if len(name) < 10 {
		return ""
	}
	if _, err := time.Parse("2006-01-02", name[:10]); err != nil {
		return ""
	}
	return name[:10]
}
