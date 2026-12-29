// Package folder keeps notes as files in one folder, together with their index.
package folder

import (
	"errors"
	"fmt"
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"time"
	"unicode"

	"example.org/aimee/api"
	"example.org/aimee/index"
	"example.org/aimee/query"
)

// Notes implements api.Notes. Whoever makes one keeps the index up to date.
type Notes struct {
	Path  string
	Index *index.Index
}

// Search returns a hit for each note that matches, the best first.
func (n Notes) Search(node query.Node) ([]api.Hit, error) {
	var hits []api.Hit
	words := query.Wanted(node)
	for _, found := range n.Index.Rank(node) {
		title, body := parts(found.Text)
		score := math.Round(found.Score*1e4) / 1e4
		hits = append(hits, api.Hit{Source: found.Name, Title: title, Score: score, Excerpt: excerpt(body, words)})
	}
	return hits, nil
}

// Get looks the name up in the index and never opens a file, so no name leads out of the folder.
func (n Notes) Get(name string) (api.Note, error) {
	text, known := n.Index.Text(name)
	if !known {
		return api.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)
	}
	title, body := parts(text)
	return api.Note{Name: name, Title: title, Text: body}, nil
}

// Add stores a note under today's date and its title, and returns its name.
func (n Notes) Add(title, text string) (string, error) {
	content := title + "\n\n" + strings.TrimSpace(text) + "\n"
	start := time.Now().Format("2006-01-02") + "-" + plain(title)
	for number := 1; number <= 1000; number++ {
		name := start + ".txt"
		if number > 1 {
			name = fmt.Sprintf("%s-%d.txt", start, number)
		}
		err := create(filepath.Join(n.Path, name), content)
		if errors.Is(err, fs.ErrExist) {
			continue // the name is taken, perhaps since a moment ago
		}
		if err != nil {
			return "", err
		}
		n.Index.Put(name, content)
		return name, nil
	}
	return "", errors.New("too many notes with the title " + title)
}

// create writes a new file. O_EXCL makes "is it there?" and "create it" one step.
func create(path, content string) error {
	file, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o644)
	if err != nil {
		return err
	}
	_, err = file.WriteString(content)
	if err = errors.Join(err, file.Sync(), file.Close()); err != nil {
		os.Remove(path) // no half notes
	}
	return err
}

// plain keeps only letters and digits, so that no title leads to another folder.
func plain(title string) string {
	words := strings.FieldsFunc(strings.ToLower(title), func(c rune) bool {
		return !unicode.IsLetter(c) && !unicode.IsDigit(c)
	})
	name := []rune(strings.Join(words, "-"))
	short := strings.Trim(string(name[:min(len(name), 50)]), "-")
	if short == "" {
		return "note"
	}
	return short
}

// parts separates the title, which is the first line, from the rest.
func parts(text string) (title, body string) {
	title, body, _ = strings.Cut(strings.TrimSpace(text), "\n")
	return strings.TrimSpace(title), strings.TrimSpace(body)
}

// excerpt returns the first line with one of the words, or else the first line.
func excerpt(body string, words []string) string {
	lines := strings.Split(body, "\n")
	best := lines[0]
	for _, line := range lines {
		if slices.ContainsFunc(query.Split(line), func(word string) bool { return slices.Contains(words, word) }) {
			best = line
			break
		}
	}
	letters := []rune(strings.TrimSpace(best))
	if len(letters) > 200 {
		return string(letters[:200]) + "…"
	}
	return string(letters)
}
