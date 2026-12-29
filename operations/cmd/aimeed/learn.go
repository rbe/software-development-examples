package main

import (
	"context"
	"log/slog"
	"time"

	"example.org/aimee/core"
)

// learn gives vectors to new and changed notes, until ctx ends. It runs beside everything else,
// because a model takes its time. A problem that stays the same stands in the log once.
func learn(ctx context.Context, every time.Duration, embedder core.Embedder, vectors core.Vectors) {
	last := ""
	for {
		start := time.Now()
		number, err := core.Learn(ctx, embedder, vectors)
		if number > 0 {
			slog.Info("learned", "notes", number, "ms", time.Since(start).Milliseconds())
		}
		if ctx.Err() != nil {
			return // the rest is learned after the next start
		}
		problem := ""
		if err != nil {
			problem = err.Error()
		}
		if problem != last && problem != "" {
			slog.Warn("not learned", "error", problem)
		}
		last = problem
		select {
		case <-ctx.Done():
			return
		case <-time.After(every):
		}
	}
}
