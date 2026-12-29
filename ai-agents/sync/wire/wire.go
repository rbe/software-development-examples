// Package wire carries changes between two devices over HTTP: a handler for the one that waits for
// connections, and a client for the one that makes them.
package wire

import (
	"bytes"
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"log"
	"net"
	"net/http"
	"net/url"
	"time"

	"example.org/aimee/sync"
)

const maxBody = 8 * sync.MaxText // JSON writes some characters longer than they are

// ShortestKey is the least number of characters in the key that both devices share.
const ShortestKey = 20

type answer struct {
	Outcome sync.Outcome `json:"outcome,omitempty"`
	Error   string       `json:"error,omitempty"`
}

// New returns the handler for a replica. Only somebody with the key gets an answer. Every
// change that arrives is reported.
func New(replica *sync.Replica, key string, report func(sync.Change, sync.Outcome)) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /states", func(w http.ResponseWriter, r *http.Request) {
		states, leftOut, err := replica.States()
		if leftOut != nil {
			log.Println("Left out:", leftOut)
		}
		if err != nil {
			log.Println("Failed:", err)
			send(w, http.StatusInternalServerError, answer{Error: "the folder of notes cannot be read"})
			return
		}
		send(w, http.StatusOK, states)
	})
	mux.HandleFunc("GET /changes/{name}", func(w http.ResponseWriter, r *http.Request) {
		change, err := replica.Get(r.PathValue("name"))
		if errors.Is(err, fs.ErrNotExist) {
			send(w, http.StatusNotFound, answer{Error: "there is no note with this name"})
			return
		}
		if err != nil {
			log.Println("Failed:", err)
			send(w, http.StatusInternalServerError, answer{Error: "the note cannot be read"})
			return
		}
		send(w, http.StatusOK, change)
	})
	mux.HandleFunc("PUT /changes/{name}", func(w http.ResponseWriter, r *http.Request) {
		var change sync.Change
		err := json.NewDecoder(http.MaxBytesReader(w, r.Body, maxBody)).Decode(&change)
		if err != nil || change.Name != r.PathValue("name") {
			send(w, http.StatusBadRequest, answer{Error: "needed: a change as JSON, with the name from the address"})
			return
		}
		outcome, err := replica.Receive(change)
		if errors.Is(err, sync.ErrRefused) {
			send(w, http.StatusBadRequest, answer{Error: err.Error()})
			return
		}
		if err != nil {
			log.Println("Not stored:", err)
			send(w, http.StatusInternalServerError, answer{Error: "the change was not stored"})
			return
		}
		report(change, outcome)
		send(w, http.StatusOK, answer{Outcome: outcome})
	})
	expected := sha256.Sum256([]byte("Bearer " + key))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		got := sha256.Sum256([]byte(r.Header.Get("Authorization")))
		if subtle.ConstantTimeCompare(got[:], expected[:]) != 1 {
			send(w, http.StatusUnauthorized, answer{Error: "wrong key"})
			return
		}
		mux.ServeHTTP(w, r)
	})
}

func send(w http.ResponseWriter, status int, content any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store") // notes are private
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(content); err != nil {
		log.Println("Not sent:", err) // the other side has gone
	}
}

// Client is a sync.Peer at the other end of a connection.
type Client struct {
	address, key string
	http         *http.Client
}

var _ sync.Peer = (*Client)(nil)

// NewClient returns a client for an address such as https://workshop.example. The key would be
// readable on the way without encryption, so http:// is only for this computer.
func NewClient(address, key string) (*Client, error) {
	u, err := url.Parse(address)
	if err != nil {
		return nil, err
	}
	ip := net.ParseIP(u.Hostname())
	if u.Scheme != "https" && !(u.Scheme == "http" && ip != nil && ip.IsLoopback()) {
		return nil, fmt.Errorf("%s: needed is https://, or http://127.0.0.1", address)
	}
	return &Client{u.JoinPath("/").String(), key, &http.Client{Timeout: 10 * time.Second}}, nil
}

// States asks what the other device knows about every note.
func (c *Client) States(ctx context.Context) (map[string]sync.State, error) {
	var states map[string]sync.State
	err := c.ask(ctx, http.MethodGet, "states", nil, &states)
	return states, err
}

// Fetch gets the last change of a note.
func (c *Client) Fetch(ctx context.Context, name string) (sync.Change, error) {
	var change sync.Change
	err := c.ask(ctx, http.MethodGet, "changes/"+url.PathEscape(name), nil, &change)
	return change, err
}

// Deliver hands over a change. After an error, it may have arrived or not. Deliver it again.
func (c *Client) Deliver(ctx context.Context, change sync.Change) (sync.Outcome, error) {
	body, err := json.Marshal(change)
	if err != nil {
		return "", err
	}
	var a answer
	err = c.ask(ctx, http.MethodPut, "changes/"+url.PathEscape(change.Name), body, &a)
	return a.Outcome, err
}

func (c *Client) ask(ctx context.Context, method, path string, body []byte, result any) error {
	request, err := http.NewRequestWithContext(ctx, method, c.address+path, bytes.NewReader(body))
	if err != nil {
		return err
	}
	request.Header.Set("Authorization", "Bearer "+c.key)
	response, err := c.http.Do(request)
	if err != nil {
		return err
	}
	defer response.Body.Close()
	content := io.LimitReader(response.Body, 64*sync.MaxText)
	if response.StatusCode != http.StatusOK {
		var a answer
		json.NewDecoder(content).Decode(&a) // without a reason, the status must do
		if response.StatusCode < 500 {
			return fmt.Errorf("the other device: %w, status %d: %s", sync.ErrRefused, response.StatusCode, a.Error)
		}
		return fmt.Errorf("the other device failed, status %d: %s", response.StatusCode, a.Error)
	}
	return json.NewDecoder(content).Decode(result)
}
