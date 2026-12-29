// aimeed keeps the notes in a database, follows the folder of notes, and shows them in the browser
// to users who are logged in. "aimeed user NAME" makes a user.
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
	"strings"
	"syscall"
	"time"

	"example.org/aimee/api"
	"example.org/aimee/document"
	"example.org/aimee/reader"
	"example.org/aimee/store"
	"example.org/aimee/watch"
	"example.org/aimee/web"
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
	database := setting("AIMEE_DB", "aimee.db")
	if len(os.Args) == 3 && os.Args[1] == "user" {
		if err := setUser(database, os.Args[2]); err != nil {
			log.Fatal(err)
		}
		return
	}
	if len(os.Args) > 1 {
		log.Fatal("Usage: aimeed, or aimeed user NAME")
	}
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
	if err := run(ctx, path, database, port, every, workers); err != nil {
		log.Fatal(err)
	}
	fmt.Println("Stopped.")
}

// other returns the other service for the login, if there is one. Aimee works without it.
func other(address string) *web.Other {
	issuer := os.Getenv("AIMEE_OIDC_ISSUER")
	if issuer == "" {
		return nil
	}
	service, err := web.NewOther(issuer, os.Getenv("AIMEE_OIDC_ID"), os.Getenv("AIMEE_OIDC_SECRET"), address)
	if err != nil {
		log.Println("Only the password works for the login:", err)
		return nil
	}
	return service
}

func run(ctx context.Context, path, database string, port int, every time.Duration, workers int) error {
	// Always this computer. A program in front of aimeed brings TLS and the way to the outside.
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

	notes, err := store.Open(database)
	if err != nil {
		return err
	}
	defer notes.Close()
	remove := func(name string) {
		if err := notes.Delete(name); err != nil {
			log.Println("Not deleted:", err)
		}
	}
	take := func(d *document.Document) {
		if d.State() == document.Failed {
			log.Println("Skipped:", d.Problem())
			remove(d.Name())
			return
		}
		d.Index()
		if err := notes.Put(d); err != nil {
			log.Println("Not stored:", err)
		}
	}

	// Files may have gone while the service was not running.
	known, err := notes.Files()
	if err != nil {
		return err
	}
	for _, name := range known {
		if _, exists := state[name]; !exists {
			remove(name)
			fmt.Println("deleted:", name)
		}
	}
	start := time.Now()
	reader.Read(ctx, path, slices.Sorted(maps.Keys(state)), workers, take)
	took := time.Since(start).Milliseconds()
	number, err := notes.Len()
	if err != nil {
		return err
	}
	fmt.Printf("Stored in %s: %d notes, after %d ms\n", database, number, took)

	address := strings.TrimSuffix(setting("AIMEE_ADDRESS", "http://"+listener.Addr().String()), "/")
	pages, err := web.New(notes, address, other(address))
	if err != nil {
		return err
	}
	ctx, cancel := context.WithCancel(ctx)
	answered := make(chan error, 1)
	go func() {
		defer cancel() // without the interface, there is no reason to go on watching
		answered <- api.Serve(ctx, listener, pages)
	}()
	fmt.Printf("Listening on http://%s\n", listener.Addr())

	err = watch.Folder(ctx, path, every, state, func(change watch.Change) {
		if change.Kind == "deleted" {
			remove(change.Name)
		} else {
			reader.Read(ctx, path, []string{change.Name}, 1, take)
		}
		fmt.Printf("%s: %s\n", change.Kind, change.Name)
	})
	cancel()
	return errors.Join(err, <-answered)
}
