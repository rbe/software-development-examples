// Replay gives the events of a log to an index and asks it one query.
package main

import (
	"fmt"
	"log/slog"
	"os"
	"path/filepath"
	"slices"
	"strings"

	"example.org/practice/index"
	"example.org/practice/query"
)

func main() {
	if len(os.Args) != 4 {
		fmt.Fprintln(os.Stderr, "usage: replay FOLDER LOG QUERY")
		os.Exit(2)
	}
	if os.Getenv("AIMEE_LOG") == "debug" {
		options := slog.HandlerOptions{Level: slog.LevelDebug}
		slog.SetDefault(slog.New(slog.NewTextHandler(os.Stderr, &options)))
	}

	folder, events := os.Args[1], os.Args[2]
	node, err := query.Parse(os.Args[3])
	stopAt(err)
	lines, err := os.ReadFile(events)
	stopAt(err)

	notes := index.New()
	for _, line := range strings.Split(string(lines), "\n") {
		name := field(line, "name")
		switch field(line, "msg") {
		case "new", "changed":
			text, err := os.ReadFile(filepath.Join(folder, name))
			stopAt(err)
			notes.Put(name, string(text))
		case "deleted":
			notes.Delete(name)
		}
	}

	found := notes.Search(node)
	for _, name := range found {
		fmt.Println(name)
	}
	fmt.Println("Found:", len(found))

	missed := 0
	for _, name := range notes.Slowly(node) {
		if !slices.Contains(found, name) {
			fmt.Println("Missed:", name)
			missed++
		}
	}
	if missed > 0 {
		os.Exit(1)
	}
}

// field returns the value after "key=" in a line of the log.
func field(line, key string) string {
	for _, part := range strings.Fields(line) {
		if value, found := strings.CutPrefix(part, key+"="); found {
			return value
		}
	}
	return ""
}

// stopAt ends with exit code 2, because 1 means that a note was missed.
func stopAt(err error) {
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
}
