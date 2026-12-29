package main

import (
	"encoding/json"
	"fmt"
	"log/slog"
	"net/http"
	"time"

	"example.org/aimee/store/sqlite"
)

// version is the commit from which this program was made. The build of the image sets it.
var version = "unknown"

// health is all that a stranger may know: no names, no numbers.
type health struct {
	Well    bool   `json:"well"`
	Version string `json:"version"`
}

// withHealth answers GET /health without a login, and leaves everything else to the pages.
func withHealth(notes *sqlite.Store, pages http.Handler) http.Handler {
	mux := http.NewServeMux()
	mux.Handle("/", pages)
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {
		_, err := notes.Len() // does the database answer?
		w.Header().Set("Content-Type", "application/json")
		if err != nil {
			slog.ErrorContext(r.Context(), "not well", "error", err)
			w.WriteHeader(http.StatusServiceUnavailable)
		}
		json.NewEncoder(w).Encode(health{err == nil, version})
	})
	return mux
}

// askHealth is "aimeed health". It asks the aimeed beside it, because the image has no other program that could.
func askHealth(port string) error {
	client := http.Client{Timeout: 5 * time.Second}
	answer, err := client.Get("http://127.0.0.1:" + port + "/health")
	if err != nil {
		return err
	}
	defer answer.Body.Close()
	var found health
	if err := json.NewDecoder(answer.Body).Decode(&found); err != nil {
		return err
	}
	if !found.Well {
		return fmt.Errorf("version %s is not well", found.Version)
	}
	fmt.Printf("version %s is well\n", found.Version)
	return nil
}
