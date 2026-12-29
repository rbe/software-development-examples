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

// A format turns the content of a file into notes.
type format func(data []byte) ([]Note, error)

// formats has the format for each ending. A new kind of file needs one more line.
var formats = map[string]format{
	".md":  text(one(Markdown)),
	".csv": text(CSV),
	".ics": text(ICS),
	".pdf": PDF, // bytes, not text
}

// formatFor chooses by the ending of the name.
func formatFor(name string) (format, error) {
	ending := strings.ToLower(filepath.Ext(name))
	if read, known := formats[ending]; known {
		return read, nil
	}
	return nil, fmt.Errorf("no importer for %q", ending)
}

// Import returns the notes in a file. The ending of the name decides how the
// data is read. With an error, it returns no notes.
func Import(name string, data []byte) ([]Note, error) {
	if len(data) > largest {
		return nil, fmt.Errorf("%s: larger than 10 MiB", name)
	}
	read, err := formatFor(name)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", name, err)
	}
	notes, err := read(data)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", name, err)
	}
	return notes, nil
}

// text makes a format out of a function that reads text.
func text(read func(string) ([]Note, error)) format {
	return func(data []byte) ([]Note, error) {
		if !utf8.Valid(data) {
			return nil, errors.New("not UTF-8")
		}
		// Some programs on Windows put this invisible mark in front.
		return read(strings.TrimPrefix(string(data), "\ufeff"))
	}
}

// one fits a function that returns one note to a place that expects many.
func one(read func(string) (Note, error)) func(string) ([]Note, error) {
	return func(text string) ([]Note, error) {
		note, err := read(text)
		if err != nil {
			return nil, err
		}
		if note.Title == "" {
			return nil, errors.New("no title and no text")
		}
		return []Note{note}, nil
	}
}
