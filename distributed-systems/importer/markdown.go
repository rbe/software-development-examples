package importer

import (
	"errors"
	"fmt"
	"strings"
	"time"
)

// Markdown reads a Markdown file, which may begin with front matter.
func Markdown(text string) (Note, error) {
	text = strings.ReplaceAll(text, "\r\n", "\n")
	front, body, err := splitFrontMatter(text)
	if err != nil {
		return Note{}, err
	}
	note := Note{Text: strings.Trim(body, "\n")}
	for _, line := range front {
		switch key, value := entry(line); key {
		case "title":
			note.Title = value
		case "date":
			note.Date = value
		}
	}
	if note.Date != "" && !isDay(note.Date) {
		return Note{}, fmt.Errorf("%q is not a day like 2026-05-14", note.Date)
	}
	if note.Title == "" {
		first, _, _ := strings.Cut(note.Text, "\n")
		note.Title = strings.TrimLeft(first, "# ")
	}
	return note, nil
}

func splitFrontMatter(text string) (front []string, body string, err error) {
	lines := strings.Split(text, "\n")
	if lines[0] != "---" {
		return nil, text, nil
	}

	endIndex := -1
	for i := 1; i < len(lines); i++ {
		if lines[i] == "---" {
			endIndex = i
			break
		}
	}

	if endIndex == -1 {
		return nil, "", errors.New("missing closing front matter delimiter")
	}

	front = lines[1:endIndex]
	body = strings.Join(lines[endIndex+1:], "\n")

	return front, body, nil
}

// entry takes one line of front matter apart, such as title: "Raised beds".
func entry(line string) (key, value string) {
	key, value, _ = strings.Cut(line, ":")
	key = strings.TrimSpace(key)
	value = strings.TrimSpace(value)
	if len(value) >= 2 && value[0] == '"' && value[len(value)-1] == '"' {
		value = value[1 : len(value)-1]
	}
	return key, value
}

func isDay(text string) bool {
	_, err := time.Parse("2006-01-02", text)
	return err == nil
}
