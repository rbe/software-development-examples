package importer

import (
	"encoding/csv"
	"errors"
	"fmt"
	"io"
	"strings"
)

// CSV reads a table whose first row names the columns date, title and text.
func CSV(text string) ([]Note, error) {
	reader := csv.NewReader(strings.NewReader(text))
	header, err := reader.Read()
	if err != nil {
		return nil, fmt.Errorf("line 1: %w", err)
	}
	column := map[string]int{}
	for i, name := range header {
		column[strings.ToLower(strings.TrimSpace(name))] = i
	}
	if _, found := column["title"]; !found {
		return nil, errors.New("line 1: there is no column title")
	}

	var notes []Note
	for {
		row, err := reader.Read()
		if err == io.EOF {
			return notes, nil
		}
		var broken *csv.ParseError
		if errors.As(err, &broken) {
			return nil, fmt.Errorf("line %d: %w", broken.StartLine, broken.Err)
		}
		value := func(name string) string {
			if i, found := column[name]; found {
				return strings.TrimSpace(row[i])
			}
			return ""
		}
		note := Note{Date: value("date"), Title: value("title"), Text: value("text")}
		line, _ := reader.FieldPos(0)
		if note.Title == "" {
			return nil, fmt.Errorf("line %d: the title is missing", line)
		}
		if note.Date != "" && !isDay(note.Date) {
			return nil, fmt.Errorf("line %d: %q is not a day like 2026-05-14", line, note.Date)
		}
		notes = append(notes, note)
	}
}
