// aimeed keeps an index of the folder of notes up to date and answers queries, one per line.
package main

import (
	"bufio"
	"context"
	"errors"
	"fmt"
	"io"
	"log"
	"maps"
	"os"
	"os/signal"
	"runtime"
	"slices"
	"strconv"
	"syscall"
	"time"

	"example.org/aimee/index"
	"example.org/aimee/query"
	"example.org/aimee/reader"
	"example.org/aimee/watch"
)

// setting returns an environment variable, or fallback if it is not set.
func setting(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}

func main() {
	log.SetFlags(0)
	folder := setting("AIMEE_NOTES", "notes")
	every, err := time.ParseDuration(setting("AIMEE_INTERVAL", "2s"))
	if err != nil || every <= 0 {
		log.Fatal("AIMEE_INTERVAL needs a time such as 2s or 1m")
	}
	workers, err := strconv.Atoi(setting("AIMEE_WORKERS", strconv.Itoa(runtime.GOMAXPROCS(0))))
	if err != nil || workers < 1 {
		log.Fatal("AIMEE_WORKERS needs a number from 1")
	}

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	if err := run(ctx, folder, every, workers); err != nil {
		log.Fatal(err)
	}
	fmt.Println("Stopped.")
}

func run(ctx context.Context, folder string, every time.Duration, workers int) error {
	state, err := watch.Look(folder)
	if err != nil {
		return err
	}
	fmt.Printf("Watching %s: %d notes\n", folder, len(state))

	notes := index.New()
	use := func(document reader.Document) {
		if document.Err != nil {
			log.Println("Skipped:", document.Err)
			notes.Delete(document.Name)
			return
		}
		notes.Put(document.Name, document.Text)
	}
	start := time.Now()
	reader.Read(ctx, folder, slices.Sorted(maps.Keys(state)), workers, use)
	took := time.Since(start).Milliseconds()
	fmt.Printf("Indexed %d notes in %d ms, workers: %d\n", notes.Len(), took, workers)

	go answer(os.Stdin, notes)
	return watch.Folder(ctx, folder, every, state, func(change watch.Change) {
		if change.Kind == "deleted" {
			notes.Delete(change.Name)
		} else {
			reader.Read(ctx, folder, []string{change.Name}, 1, use)
		}
		fmt.Printf("%s: %s\n", change.Kind, change.Name)
	})
}

// answer reads one query per line and prints the names of the notes that match.
func answer(input io.Reader, notes *index.Index) {
	lines := bufio.NewScanner(input)
	for lines.Scan() {
		node, err := query.Parse(lines.Text())
		var mistake *query.Error
		if errors.As(err, &mistake) {
			fmt.Println(mistake.Explain(lines.Text()))
			continue
		}
		found := notes.Search(node)
		for _, name := range found {
			fmt.Println(" ", name)
		}
		fmt.Println("Found:", len(found))
	}
}
