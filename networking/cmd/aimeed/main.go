// aimeed keeps an index of the folder of notes up to date and answers over HTTP, only on this computer.
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"maps"
	"net"
	"os"
	"os/signal"
	"runtime"
	"slices"
	"strconv"
	"syscall"
	"time"

	"example.org/aimee/api"
	"example.org/aimee/folder"
	"example.org/aimee/index"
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
	path := setting("AIMEE_NOTES", "notes")
	every, err := time.ParseDuration(setting("AIMEE_INTERVAL", "2s"))
	if err != nil || every <= 0 {
		log.Fatal("AIMEE_INTERVAL needs a time such as 2s or 1m")
	}
	workers, err := strconv.Atoi(setting("AIMEE_WORKERS", strconv.Itoa(runtime.GOMAXPROCS(0))))
	if err != nil || workers < 1 {
		log.Fatal("AIMEE_WORKERS needs a number from 1")
	}

	port, err := strconv.Atoi(setting("AIMEE_PORT", "8080"))
	if err != nil || port < 0 || port > 65535 {
		log.Fatal("AIMEE_PORT needs a number up to 65535")
	}

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	if err := run(ctx, path, port, every, workers); err != nil {
		log.Fatal(err)
	}
	fmt.Println("Stopped.")
}

func run(ctx context.Context, path string, port int, every time.Duration, workers int) error {
	// Aimee has no login yet, so it is never on any other address than this one.
	listener, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", port))
	if err != nil {
		return err
	}
	defer listener.Close()

	state, err := watch.Look(path)
	if err != nil {
		return err
	}
	fmt.Printf("Watching %s: %d notes\n", path, len(state))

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
	reader.Read(ctx, path, slices.Sorted(maps.Keys(state)), workers, use)
	took := time.Since(start).Milliseconds()
	fmt.Printf("Indexed %d notes in %d ms, workers: %d\n", notes.Len(), took, workers)

	ctx, cancel := context.WithCancel(ctx)
	answered := make(chan error, 1)
	go func() {
		defer cancel() // without the interface, there is no reason to go on watching
		answered <- api.Serve(ctx, listener, api.New(folder.Notes{Path: path, Index: notes}))
	}()
	fmt.Printf("Listening on http://%s\n", listener.Addr())

	err = watch.Folder(ctx, path, every, state, func(change watch.Change) {
		if change.Kind == "deleted" {
			notes.Delete(change.Name)
		} else {
			reader.Read(ctx, path, []string{change.Name}, 1, use)
		}
		fmt.Printf("%s: %s\n", change.Kind, change.Name)
	})
	cancel()
	return errors.Join(err, <-answered)
}
