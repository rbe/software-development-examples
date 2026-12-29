// aimeed keeps the notes in a database, follows the folder of notes, and shows them in the browser
// to users who are logged in. "aimeed user NAME" makes a user, "aimeed health" asks a running aimeed how it is.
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
	"example.org/aimee/core"
	"example.org/aimee/document"
	"example.org/aimee/feature"
	"example.org/aimee/meaning"
	"example.org/aimee/reader"
	"example.org/aimee/secret"
	"example.org/aimee/store/sqlite"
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
	if len(os.Args) == 2 && os.Args[1] == "health" {
		if err := askHealth(setting("AIMEE_PORT", "8080")); err != nil {
			log.Fatal(err)
		}
		return
	}
	if len(os.Args) > 1 {
		log.Fatal("Usage: aimeed, or aimeed user NAME, or aimeed health")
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
	key, err := secret.Read("AIMEE_OIDC_SECRET")
	if err != nil {
		log.Println("Only the password works for the login:", err)
		return nil
	}
	service, err := web.NewOther(issuer, os.Getenv("AIMEE_OIDC_ID"), key, address)
	if err != nil {
		log.Println("Only the password works for the login:", err)
		return nil
	}
	return service
}

// ways returns the ways to search, each with a line in the log. The query is private and stays out of it.
// Without a model, embedder is nil and the ways by meaning are missing.
func ways(notes *sqlite.Store, embedder core.Embedder) core.Ways {
	ways := core.Ways{"best": core.Best(notes), "newest": core.Newest(notes), "words": core.AnyWord(notes)}
	if embedder != nil {
		ways["meaning"] = core.Meaning(embedder, notes)
		ways["both"] = core.Both(ways["words"], ways["meaning"])
	}
	for name, way := range ways {
		ways[name] = core.Measured(way, func(hits int, took time.Duration) {
			log.Printf("Search, %s: %d hits in %.1f ms", name, hits, float64(took.Microseconds())/1000)
		})
	}
	return ways
}

func run(ctx context.Context, path, database string, port int, every time.Duration, workers int) error {
	// Only this computer, unless AIMEE_LISTEN says otherwise. In a container, "this computer" would be the
	// container alone. A program in front of aimeed brings TLS and the way to the outside.
	here := setting("AIMEE_LISTEN", "127.0.0.1")
	listener, err := net.Listen("tcp", net.JoinHostPort(here, strconv.Itoa(port)))
	if err != nil {
		return err
	}
	defer listener.Close()

	state, err := watch.Look(path)
	if err != nil {
		return err
	}
	fmt.Printf("Watching %s: %d notes\n", path, len(state))

	notes, err := sqlite.Open(database, time.Now)
	if err != nil {
		return err
	}
	defer notes.Close()
	owner, err := folderOwner(notes, os.Getenv("AIMEE_OWNER"))
	if err != nil {
		return err
	}
	fmt.Printf("They belong to %s\n", owner.Name)
	whose := core.Owner(owner.ID)
	if err := notes.GiveFolder(whose); err != nil {
		return err
	}
	var embedder core.Embedder // nil if Aimee knows only words
	if address := os.Getenv("AIMEE_EMBED"); address != "" {
		embedder = meaning.New(address)
	}
	aimee := core.New(ways(notes, embedder), notes, time.Now)
	if embedder != nil {
		aimee = aimee.WithVectors(notes)
	}
	if address := os.Getenv("AIMEE_CHAT"); address != "" {
		if aimee, err = answering(aimee, notes, address); err != nil {
			return err
		}
	}
	take := func(d *document.Document) {
		if err := aimee.Take(whose, d); err != nil {
			log.Println("Skipped:", err)
		}
	}
	forget := func(name string) {
		if err := aimee.Forget(whose, name); err != nil {
			log.Println("Not deleted:", err)
		}
	}

	// Files may have gone while the service was not running.
	known, err := notes.Files()
	if err != nil {
		return err
	}
	for _, name := range known {
		if _, exists := state[name]; !exists {
			forget(name)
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

	own := fmt.Sprintf("http://127.0.0.1:%d", listener.Addr().(*net.TCPAddr).Port)
	address := strings.TrimSuffix(setting("AIMEE_ADDRESS", own), "/")
	pages, err := web.New(aimee, notes, address, other(address), feature.Parse(os.Getenv("AIMEE_FEATURES")))
	if err != nil {
		return err
	}
	ctx, cancel := context.WithCancel(ctx)
	learned := make(chan struct{})
	go func() {
		defer close(learned)
		if embedder != nil {
			learn(ctx, every, embedder, notes)
		}
	}()
	answered := make(chan error, 1)
	go func() {
		defer cancel() // without the interface, there is no reason to go on watching
		answered <- api.Serve(ctx, listener, withHealth(notes, pages))
	}()
	fmt.Printf("Listening on http://%s\n", listener.Addr())

	err = watch.Folder(ctx, path, every, state, func(change watch.Change) {
		if change.Kind == "deleted" {
			forget(change.Name)
		} else {
			reader.Read(ctx, path, []string{change.Name}, 1, take)
		}
		fmt.Printf("%s: %s\n", change.Kind, change.Name)
	})
	cancel()
	<-learned // the database closes only afterwards
	return errors.Join(err, <-answered)
}
