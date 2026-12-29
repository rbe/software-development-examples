// aimeed keeps the notes in a database, follows the folder of notes, and shows them in the browser
// to users who are logged in. With a word behind it, it does one small job instead, see jobs.
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"log/slog"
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
	"example.org/aimee/measure"
	"example.org/aimee/reader"
	"example.org/aimee/secret"
	"example.org/aimee/store/sqlite"
	"example.org/aimee/trace"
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

// jobs are the small ones: aimeed health, and so on. "aimeed user NAME" makes a user.
var jobs = map[string]func(database string) error{
	"health":  func(string) error { return askHealth(setting("AIMEE_PORT", "8080")) },
	"numbers": func(string) error { return printNumbers(setting("AIMEE_NUMBERS_PORT", "8081")) },
	"copy":    func(database string) error { return copyTo(os.Stdout, database) },
	"deleted": func(database string) error { return printDeleted(os.Stdout, database) },
	"forget":  func(database string) error { return forgetAgain(os.Stdin, database) },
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
		job, known := jobs[os.Args[1]]
		if !known || len(os.Args) > 2 {
			log.Fatal("Usage: aimeed, or aimeed user NAME, or aimeed with one of: ", strings.Join(slices.Sorted(maps.Keys(jobs)), ", "))
		}
		if err := job(database); err != nil {
			log.Fatal(err)
		}
		return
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
	slog.SetDefault(slog.New(trace.Log(slog.NewTextHandler(os.Stderr, nil))))
	if err := run(ctx, path, database, port, every, workers); err != nil {
		slog.Error("the end", "error", err)
		os.Exit(1)
	}
	slog.Info("stopped")
}

// other returns the other service for the login, if there is one. Aimee works without it.
func other(address string) *web.Other {
	issuer := os.Getenv("AIMEE_OIDC_ISSUER")
	if issuer == "" {
		return nil
	}
	key, err := secret.Read("AIMEE_OIDC_SECRET")
	if err != nil {
		slog.Warn("only the password works for the login", "error", err)
		return nil
	}
	service, err := web.NewOther(issuer, os.Getenv("AIMEE_OIDC_ID"), key, address)
	if err != nil {
		slog.Warn("only the password works for the login", "error", err)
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
		ways[name] = core.Measured(way, func(ctx context.Context, hits int, took time.Duration) {
			slog.InfoContext(ctx, "search", "way", name, "hits", hits, "ms", took.Milliseconds())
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
	slog.Info("watching", "folder", path, "notes", len(state))

	notes, err := sqlite.Open(database, time.Now)
	if err != nil {
		return err
	}
	defer notes.Close()
	owner, err := folderOwner(notes, os.Getenv("AIMEE_OWNER"))
	if err != nil {
		return err
	}
	whose := core.Owner(owner.ID)
	if err := notes.GiveFolder(whose); err != nil {
		return err
	}
	var embedder core.Embedder // nil if Aimee knows only words
	if address := os.Getenv("AIMEE_EMBED"); address != "" {
		embedder = meaning.New(address)
	}
	numbers := measure.New()
	aimee := core.New(ways(notes, embedder), notes, time.Now)
	if embedder != nil {
		aimee = aimee.WithVectors(notes)
	}
	if address := os.Getenv("AIMEE_CHAT"); address != "" {
		if aimee, err = answering(aimee, notes, address, numbers); err != nil {
			return err
		}
	}
	take := func(d *document.Document) {
		if err := aimee.Take(whose, d); err != nil {
			slog.Warn("skipped", "error", err)
		}
	}
	forget := func(name string) {
		if err := aimee.Forget(whose, name); err != nil {
			slog.Error("not deleted", "error", err)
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
			slog.Info("folder", "note", "deleted")
		}
	}
	start := time.Now()
	reader.Read(ctx, path, slices.Sorted(maps.Keys(state)), workers, take)
	took := time.Since(start).Milliseconds()
	number, err := notes.Len()
	if err != nil {
		return err
	}
	slog.Info("stored", "notes", number, "ms", took)

	own := fmt.Sprintf("http://127.0.0.1:%d", listener.Addr().(*net.TCPAddr).Port)
	address := strings.TrimSuffix(setting("AIMEE_ADDRESS", own), "/")
	pages, err := web.New(aimee, notes, address, other(address), feature.Parse(os.Getenv("AIMEE_FEATURES")))
	if err != nil {
		return err
	}
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	if port := os.Getenv("AIMEE_NUMBERS_PORT"); port != "" {
		if err := showNumbers(ctx, port, numbers); err != nil {
			return err
		}
	}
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
		answered <- api.Serve(ctx, listener, watched(numbers, withHealth(notes, pages)))
	}()
	slog.Info("listening", "address", "http://"+listener.Addr().String())

	err = watch.Folder(ctx, path, every, state, func(change watch.Change) {
		if change.Kind == "deleted" {
			forget(change.Name)
		} else {
			reader.Read(ctx, path, []string{change.Name}, 1, take)
		}
		slog.Info("folder", "note", change.Kind) // not which one: the name says too much
	})
	cancel()
	<-learned // the database closes only afterwards
	return errors.Join(err, <-answered)
}
