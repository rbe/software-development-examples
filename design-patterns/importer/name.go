package importer

import "example.org/aimee/document"

// FileName makes a file name from a note, such as 2026-05-14-book-club.txt.
func FileName(note Note) string { return document.FileName(note.Date, note.Title) }
