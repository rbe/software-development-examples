// Package chat asks a language model that speaks the form of chat completions, on this computer or rented.
// The model gets the question and the chosen notes, but never learns whose they are.
package chat

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"strings"

	"example.org/aimee/core"
	"example.org/aimee/query"
	"example.org/aimee/trace"
)

// Service is a model at some address.
type Service struct {
	address, model, key string
	client              *http.Client
}

var _ core.Model = (*Service)(nil)

// New returns the model with this name at an address such as http://127.0.0.1:8090/v1. A model on this
// computer needs no key. With a key, the address must begin with https://, or the key could be read on the way.
func New(address, model, key string) (*Service, error) {
	u, err := url.Parse(address)
	if err != nil {
		return nil, err
	}
	ip := net.ParseIP(u.Hostname())
	here := ip != nil && ip.IsLoopback()
	if u.Host == "" || u.Scheme != "https" && (u.Scheme != "http" || key != "" && !here) {
		return nil, fmt.Errorf("the address of the model needs https://, or http:// without a key")
	}
	// Notes go to this address and nowhere else.
	stay := func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	return &Service{u.JoinPath("chat/completions").String(), model, key, &http.Client{CheckRedirect: stay}}, nil
}

// Answer keeps the contract of core.Model.
func (s *Service) Answer(ctx context.Context, question string, notes []core.Note) (core.Draft, core.Cost, error) {
	var text strings.Builder
	for i, note := range notes {
		fmt.Fprintf(&text, "Note %d: %s\nDate: %s\n%s\n\n", i+1, note.Title, query.DateOf(note.Name), strings.TrimSpace(note.Text))
	}
	fmt.Fprintf(&text, "Question: %s", question)
	var draft core.Draft
	cost, err := s.complete(ctx, answerRules, text.String(), answerForm, &draft)
	return draft, cost, err
}

// Query keeps the contract of core.Model.
func (s *Service) Query(ctx context.Context, question, today string) (string, core.Cost, error) {
	var wish struct{ Query string }
	cost, err := s.complete(ctx, queryRules, "Today is "+today+".\nQuestion: "+question, queryForm, &wish)
	return wish.Query, cost, err
}

type message struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type object map[string]any

const maxTokens = 200 // that the model may write

// complete sends one request in the form of chat completions, and reads the JSON that the model wrote into result.
func (s *Service) complete(ctx context.Context, rules, text, form string, result any) (core.Cost, error) {
	body, err := json.Marshal(object{
		"model":    s.model,
		"messages": []message{{"system", rules}, {"user", text}},
		"response_format": object{"type": "json_schema", "json_schema": object{
			"name": "answer", "strict": true, "schema": json.RawMessage(form)}},
		"max_tokens":  maxTokens,
		"temperature": 0,
	})
	if err != nil {
		return core.Cost{}, err
	}
	var answer struct {
		Choices []struct {
			Message message
			Finish  string `json:"finish_reason"`
		}
		Usage struct {
			Read    int `json:"prompt_tokens"`
			Written int `json:"completion_tokens"`
		}
	}
	if err := s.post(ctx, body, &answer); err != nil {
		return core.Cost{}, fmt.Errorf("%w: %w", core.ErrNoModel, err)
	}
	cost := core.Cost(answer.Usage)
	if len(answer.Choices) == 0 || answer.Choices[0].Finish != "stop" {
		return cost, fmt.Errorf("%w: it did not finish", core.ErrNoModel)
	}
	if err := json.Unmarshal([]byte(answer.Choices[0].Message.Content), result); err != nil {
		return cost, fmt.Errorf("%w: it did not keep to the form", core.ErrNoModel)
	}
	return cost, nil
}

const maxAnswer = 1 << 20 // bytes

func (s *Service) post(ctx context.Context, body []byte, answer any) error {
	request, err := http.NewRequestWithContext(ctx, http.MethodPost, s.address, bytes.NewReader(body))
	if err != nil {
		return err
	}
	request.Header.Set("Content-Type", "application/json")
	trace.Pass(ctx, request.Header)
	if s.key != "" {
		request.Header.Set("Authorization", "Bearer "+s.key)
	}
	response, err := s.client.Do(request)
	if err != nil {
		return err
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		// The text of the answer may repeat the question, and the log must not have it.
		return fmt.Errorf("status %d", response.StatusCode)
	}
	return json.NewDecoder(io.LimitReader(response.Body, maxAnswer)).Decode(answer)
}
