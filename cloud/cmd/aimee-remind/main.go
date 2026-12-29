// aimee-remind prints the dates in a folder of notes that come soon.
package main

import (
	"context"
	"fmt"
	"log"
	"maps"
	"os"
	"slices"
	"strconv"
	"time"

	"example.org/aimee/document"
	"example.org/aimee/query"
	"example.org/aimee/reader"
	"example.org/aimee/remind"
	"example.org/aimee/watch"
)

func main() {
	log.SetFlags(0)
	if len(os.Args) < 3 || len(os.Args) > 4 {
		log.Fatal("Usage: aimee-remind FOLDER DAYS [TODAY], for example: aimee-remind notes 14")
	}
	days, err := strconv.Atoi(os.Args[2])
	if err != nil || days < 0 {
		log.Fatal("DAYS needs a number from 0")
	}
	today := time.Now()
	if len(os.Args) == 4 {
		if today, err = time.Parse(time.DateOnly, os.Args[3]); err != nil {
			log.Fatal("TODAY needs a day such as 2026-06-01")
		}
	}
	all, err := collect(os.Args[1], today)
	if err != nil {
		log.Fatal(err)
	}
	for _, r := range remind.Due(all, today, days) {
		fmt.Println(remind.Line(r, today))
	}
}

// collect returns a reminder for every date in every note. A note without a date counts as written today.
func collect(folder string, today time.Time) ([]remind.Reminder, error) {
	state, err := watch.Look(folder)
	if err != nil {
		return nil, err
	}
	var all []remind.Reminder
	reader.Read(context.Background(), folder, slices.Sorted(maps.Keys(state)), 1, func(d *document.Document) {
		if d.Problem() != nil {
			log.Println("Skipped:", d.Problem())
			return
		}
		written, err := time.Parse(time.DateOnly, query.DateOf(d.Name()))
		if err != nil {
			written = today
		}
		for _, day := range remind.Dates(d.Title()+"\n"+d.Text(), written) {
			all = append(all, remind.Reminder{Day: day, Note: d.Name(), Title: d.Title()})
		}
	})
	return all, nil
}
