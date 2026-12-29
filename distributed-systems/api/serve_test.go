package api

import (
	"context"
	"io"
	"net"
	"net/http"
	"testing"
	"time"
)

func TestServeFinishesTheLastAnswer(t *testing.T) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	slow := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		cancel() // the service is told to stop in the middle of a request
		time.Sleep(100 * time.Millisecond)
		io.WriteString(w, "complete")
	})
	ended := make(chan error, 1)
	go func() { ended <- Serve(ctx, listener, slow) }()

	answer, err := http.Get("http://" + listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	defer answer.Body.Close()
	if body, err := io.ReadAll(answer.Body); string(body) != "complete" || err != nil {
		t.Errorf("got %q, %v", body, err)
	}
	if err := <-ended; err != nil {
		t.Error(err)
	}
}
