package importer

import (
	"strings"

	"example.org/aimee/document"
	"example.org/aimee/pdf"
)

// PDF returns the text of a PDF file as one note. Its first line is the title.
func PDF(data []byte) ([]Note, error) {
	text, err := pdf.Text(data)
	if err != nil {
		return nil, err
	}
	first, rest, _ := strings.Cut(text, "\n")
	title, err := document.CleanTitle(first)
	if err != nil { // too long for a title, so keep it in the text
		title, rest = "PDF without a title", text
	}
	return []Note{{Title: title, Text: strings.TrimSpace(rest)}}, nil
}
