package trace

import (
	"context"
	"log/slog"
	"net/http"
	"regexp"
	"strings"
	"testing"
)

func TestOneNumberEverywhere(t *testing.T) {
	var text strings.Builder
	log := slog.New(Log(slog.NewTextHandler(&text, nil)))
	ctx := Begin(t.Context())
	header := http.Header{}
	Pass(ctx, header)
	parts := regexp.MustCompile(`^00-([0-9a-f]{32})-[0-9a-f]{16}-01$`).FindStringSubmatch(header.Get("traceparent"))
	if parts == nil {
		t.Fatalf("not in the form of the standard: %q", header)
	}
	log.InfoContext(ctx, "search")
	if !strings.Contains(text.String(), " trace="+parts[1][:8]) {
		t.Errorf("the log has another number: %s", text.String())
	}
	if other := Begin(t.Context()); other.Value(key{}) == ctx.Value(key{}) {
		t.Error("two requests with one number")
	}
}

func TestWithoutANumber(t *testing.T) {
	var text strings.Builder
	header := http.Header{}
	Pass(context.Background(), header)
	slog.New(Log(slog.NewTextHandler(&text, nil))).Info("start")
	if len(header) != 0 || strings.Contains(text.String(), "trace") {
		t.Errorf("%v %s", header, text.String())
	}
}
