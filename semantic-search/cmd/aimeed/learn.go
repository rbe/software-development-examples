package main

import (
	"context"
	"log"
	"time"

	"example.org/aimee/core"
)

// learn gives vectors to new and changed notes, until ctx ends. It runs beside everything else,
// because a model takes its time. A problem that stays the same stands in the log once.
func learn(ctx context.Context, every time.Duration, embedder core.Embedder, vectors core.Vectors) {
	last := ""
	for {
		start := time.Now()
		number, err := core.Learn(embedder, vectors)
		if number > 0 {
			log.Printf("Learned: %d notes in %.1f s", number, time.Since(start).Seconds())
		}
		problem := ""
		if err != nil {
			problem = err.Error()
		}
		if problem != last && problem != "" {
			log.Println("Not learned:", problem)
		}
		last = problem
		select {
		case <-ctx.Done():
			return
		case <-time.After(every):
		}
	}
}
