// aimee-sync keeps the folders of notes on two devices alike. One device waits with
// "aimee-sync serve", the other one connects with "aimee-sync once ADDRESS" or "aimee-sync follow ADDRESS".
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"math/rand/v2"
	"net"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"example.org/aimee/secret"
	"example.org/aimee/sync"
	"example.org/aimee/sync/folder"
	"example.org/aimee/sync/wire"
)

const usage = `Usage: aimee-sync serve
       aimee-sync once ADDRESS
       aimee-sync follow ADDRESS`

func setting(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}

func main() {
	log.SetFlags(0)
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	if err := run(ctx, os.Args[1:]); err != nil {
		log.Fatal(err)
	}
}

func run(ctx context.Context, words []string) error {
	key, err := secret.Read("AIMEE_SYNC_KEY")
	if err != nil {
		return err
	}
	if len(key) < wire.ShortestKey {
		return fmt.Errorf("AIMEE_SYNC_KEY needs at least %d characters, the same on both devices", wire.ShortestKey)
	}
	notes, err := folder.Open(setting("AIMEE_NOTES", "notes"))
	if err != nil {
		return err
	}
	defer notes.Close()
	replica, err := sync.Open(os.Getenv("AIMEE_DEVICE"), notes, notes)
	if err != nil {
		return fmt.Errorf("AIMEE_DEVICE: %w", err)
	}
	switch {
	case len(words) == 1 && words[0] == "serve":
		return serve(ctx, replica, key)
	case len(words) == 2 && (words[0] == "once" || words[0] == "follow"):
		other, err := wire.NewClient(words[1], key)
		if err != nil {
			return err
		}
		if words[0] == "follow" {
			return follow(ctx, replica, other)
		}
		report, err := replica.Exchange(ctx, other)
		fmt.Println(report)
		return errors.Join(report.LeftOut, err)
	}
	return errors.New(usage)
}

func serve(ctx context.Context, replica *sync.Replica, key string) error {
	// Always this computer, like aimeed. A program in front brings TLS and the way to the outside.
	listener, err := net.Listen("tcp", "127.0.0.1:"+setting("AIMEE_SYNC_PORT", "8070"))
	if err != nil {
		return err
	}
	fmt.Printf("Waiting on http://%s\n", listener.Addr())
	server := &http.Server{
		Handler: wire.New(replica, key, func(change sync.Change, outcome sync.Outcome) {
			fmt.Printf("%s: %s, change %s\n", outcome, change.Name, change.ID)
		}),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       30 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       time.Minute,
	}
	go func() {
		<-ctx.Done()
		patience, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		server.Shutdown(patience)
	}()
	if err := server.Serve(listener); !errors.Is(err, http.ErrServerClosed) {
		return err
	}
	return nil
}

// follow repeats the exchange until ctx ends. After a failure, it waits longer each time.
func follow(ctx context.Context, replica *sync.Replica, other sync.Peer) error {
	every, err := time.ParseDuration(setting("AIMEE_INTERVAL", "2s"))
	if err != nil || every <= 0 {
		return errors.New("AIMEE_INTERVAL needs a time such as 2s or 1m")
	}
	failures, leftOut := 0, ""
	for ctx.Err() == nil {
		report, err := replica.Exchange(ctx, other)
		if report.Fetched+report.Delivered > 0 {
			fmt.Println(report)
		}
		if now := fmt.Sprint(report.LeftOut); report.LeftOut != nil && now != leftOut {
			log.Println("Left out:", now) // once, not in every round
			leftOut = now
		}
		if errors.Is(err, sync.ErrRefused) {
			return err // the same request would be refused again
		}
		wait := every
		if err != nil {
			failures++
			wait += sync.Wait(failures, rand.Float64())
			log.Printf("%v\nNext attempt in %.1f s", err, wait.Seconds())
		} else {
			failures = 0
		}
		select {
		case <-ctx.Done():
		case <-time.After(wait):
		}
	}
	return nil
}
