// Package meaning asks the service in embed/ for the vectors of texts, over HTTP. The service gets
// notes and questions in full, but never learns whose they are.
package meaning

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"strings"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/trace"
)

// Service is the program embed/service.py at some address.
type Service struct {
	address string
	client  *http.Client
}

// The compiler checks that nothing is missing.
var _ core.Embedder = (*Service)(nil)

// New returns the service at an address such as http://127.0.0.1:8060. It does not ask it anything yet.
func New(address string) *Service {
	// Notes go to this address and nowhere else, so an answer that points to another one is no help.
	stay := func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	return &Service{strings.TrimSuffix(address, "/"), &http.Client{Timeout: time.Minute, CheckRedirect: stay}}
}

// Model keeps the contract of core.Embedder.
func (s *Service) Model(ctx context.Context) (string, error) {
	var answer struct{ Model string }
	err := s.ask(ctx, "GET", "/model", nil, &answer)
	return answer.Model, err
}

// Document keeps the contract of core.Embedder.
func (s *Service) Document(ctx context.Context, title, text string) ([]core.Piece, error) {
	var answer struct{ Pieces []core.Piece }
	err := s.ask(ctx, "POST", "/document", map[string]string{"title": title, "text": text}, &answer)
	if err == nil && len(answer.Pieces) == 0 {
		err = fmt.Errorf("%w: no vectors for a note", core.ErrNoMeaning)
	}
	return answer.Pieces, err
}

// Question keeps the contract of core.Embedder.
func (s *Service) Question(ctx context.Context, text string) (core.Vector, error) {
	var answer struct{ Vector core.Vector }
	err := s.ask(ctx, "POST", "/question", map[string]string{"text": text}, &answer)
	return answer.Vector, err
}

const maxAnswer = 64 << 20 // bytes

func (s *Service) ask(ctx context.Context, method, path string, question, answer any) error {
	body, err := json.Marshal(question)
	if err != nil {
		return err
	}
	request, err := http.NewRequestWithContext(ctx, method, s.address+path, bytes.NewReader(body))
	if err != nil {
		return err
	}
	request.Header.Set("Content-Type", "application/json")
	trace.Pass(ctx, request.Header)
	response, err := s.client.Do(request)
	if err != nil {
		return fmt.Errorf("%w: %w", core.ErrNoMeaning, err)
	}
	defer response.Body.Close()
	if response.StatusCode == http.StatusUnprocessableEntity {
		return fmt.Errorf("the model refuses a text") // only this text, so the others can go on
	}
	if response.StatusCode != http.StatusOK {
		return fmt.Errorf("%w: status %d", core.ErrNoMeaning, response.StatusCode)
	}
	if err := json.NewDecoder(io.LimitReader(response.Body, maxAnswer)).Decode(answer); err != nil {
		return fmt.Errorf("%w: %w", core.ErrNoMeaning, err)
	}
	return nil
}
