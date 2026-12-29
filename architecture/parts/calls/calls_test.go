// Package calls compares a call inside one program with the same question over HTTP.
package calls

import (
	"io"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"example.org/aimee/api"
	"example.org/aimee/core"
	"example.org/aimee/store/memory"
)

func start(b *testing.B) (*core.Aimee, string) {
	notes := memory.New()
	aimee := core.New(core.Ways{"best": core.Best(notes)}, notes, time.Now)
	name, err := aimee.Add("Ladder", "In the shed.")
	if err != nil {
		b.Fatal(err)
	}
	return aimee, name
}

func BenchmarkInside(b *testing.B) {
	aimee, name := start(b)
	for b.Loop() {
		if _, err := aimee.Get(name); err != nil {
			b.Fatal(err)
		}
	}
}

func BenchmarkOverHTTP(b *testing.B) {
	aimee, name := start(b)
	service := httptest.NewServer(api.New(aimee))
	defer service.Close()
	for b.Loop() {
		answer, err := http.Get(service.URL + "/notes/" + name)
		if err != nil {
			b.Fatal(err)
		}
		io.Copy(io.Discard, answer.Body)
		answer.Body.Close()
	}
}
