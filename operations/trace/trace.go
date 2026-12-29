// Package trace gives each request a number of its own. It goes with the context through Aimee, stands in
// every line of the log, and is handed on to the services that Aimee asks.
package trace

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"net/http"
)

type key struct{}

// Begin returns a context with a new number. A number from outside is never taken over.
func Begin(ctx context.Context) context.Context {
	number := make([]byte, 16)
	rand.Read(number)
	return context.WithValue(ctx, key{}, hex.EncodeToString(number))
}

// Pass writes the number into a request to another service, in the form of the standard W3C Trace Context.
func Pass(ctx context.Context, header http.Header) {
	if number, ok := ctx.Value(key{}).(string); ok {
		header.Set("traceparent", "00-"+number+"-"+number[:16]+"-01")
	}
}

// Log returns a handler that puts the first eight digits of the number into each line.
func Log(next slog.Handler) slog.Handler { return handler{next} }

type handler struct{ slog.Handler }

func (h handler) Handle(ctx context.Context, line slog.Record) error {
	if number, ok := ctx.Value(key{}).(string); ok {
		line.AddAttrs(slog.String("trace", number[:8]))
	}
	return h.Handler.Handle(ctx, line)
}
