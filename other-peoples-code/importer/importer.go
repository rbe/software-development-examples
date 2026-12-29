// Package importer turns files from other programs into notes.
package importer

import (
	"errors"
	"fmt"
	"path/filepath"
	"strings"
	"unicode/utf8"
)

// Note is one note, before it gets a file name.
type Note struct {
	Date  string // like 2026-05-14, or "" if there is none
	Title string
	Text  string
}

const largest = 10 << 20 // 10 MiB

// Import returns the notes in a file. The ending of the name decides how the
// data is read. With an error, it returns no notes.
func Import(name string, data []byte) ([]Note, error) {
	if len(data) > largest {
		return nil, fmt.Errorf("%s: larger than 10 MiB", name)
	}
	ending := strings.ToLower(filepath.Ext(name))
	if ending != ".pdf" && !utf8.Valid(data) {
		return nil, fmt.Errorf("%s: not UTF-8", name)
	}
	// Some programs on Windows put this invisible mark in front.
	text := strings.TrimPrefix(string(data), "\ufeff")

	var notes []Note
	var err error
	switch ending {
	case ".md":
		var note Note
		note, err = Markdown(text)
		if err == nil && note.Title == "" {
			err = errors.New("no title and no text")
		}
		notes = []Note{note}
	case ".csv":
		notes, err = CSV(text)
	case ".ics":
		notes, err = ICS(text)
	case ".pdf":
		notes, err = PDF(data)
	default:
		return nil, fmt.Errorf("%s: no importer for %q", name, ending)
	}
	if err != nil {
		return nil, fmt.Errorf("%s: %w", name, err)
	}
	return notes, nil
}
