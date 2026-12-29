// jobs reads lines from a calendar and shows them on a page. One function has two jobs.
package main

import (
	"fmt"
	"strings"
	"time"
)

type entry struct{ date, title string }

// read turns a line of the file into an entry.
func read(line string) entry {
	day, title, _ := strings.Cut(line, ";")
	when, err := time.Parse(time.DateOnly, day)
	if err != nil {
		return entry{"", line}
	}
	return entry{when.Format("2 January"), title} // nicer on the page
}

func main() {
	for _, line := range []string{"2026-05-14;Book club", "2026-07-03;Ferry", "2026-07-14;Picnic"} {
		e := read(line)
		fmt.Printf("%s: %s, since June: %t\n", e.date, e.title, e.date >= "2026-06")
	}
}
