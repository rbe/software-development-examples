// aimeed watches the folder of notes and prints what is new, changed or deleted.
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"os/signal"
	"syscall"
	"time"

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

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	if err := run(ctx, folder, every); err != nil {
		log.Fatal(err)
	}
	fmt.Println("Stopped.")
}

func run(ctx context.Context, folder string, every time.Duration) error {
	state, err := watch.Look(folder)
	if err != nil {
		return err
	}
	fmt.Printf("Watching %s: %d notes\n", folder, len(state))
	return watch.Folder(ctx, folder, every, state, func(change watch.Change) {
		fmt.Printf("%s: %s\n", change.Kind, change.Name)
	})
}
