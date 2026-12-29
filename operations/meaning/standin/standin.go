// Package standin takes the place of a model in the tests. It knows three subjects and nothing else.
package standin

import (
	"context"
	"math"

	"example.org/aimee/core"
	"example.org/aimee/query"
)

var subjects = map[string]int{
	"terrace": 0, "outside": 0, "garden": 0, "chestnut": 0,
	"key": 1, "door": 1, "neighbors": 1,
	"pumpkin": 2, "soup": 2, "ginger": 2,
}

// Model is a core.Embedder. Down says that it does not answer, and During runs while it calculates.
type Model struct {
	Name   string
	Down   bool
	During func()
}

var _ core.Embedder = (*Model)(nil)

func (m *Model) Model(context.Context) (string, error) {
	if m.Down {
		return "", core.ErrNoMeaning
	}
	return m.Name, nil
}

func (m *Model) Document(_ context.Context, title, text string) ([]core.Piece, error) {
	if m.Down {
		return nil, core.ErrNoMeaning
	}
	if m.During != nil {
		m.During()
	}
	return []core.Piece{{Start: 0, Length: len([]rune(text)), Vector: vector(title + "\n" + text)}}, nil
}

func (m *Model) Question(_ context.Context, text string) (core.Vector, error) {
	if m.Down {
		return nil, core.ErrNoMeaning
	}
	return vector(text), nil
}

// vector counts how often each subject occurs. The last number keeps texts without any from being 0.
func vector(text string) core.Vector {
	v := core.Vector{0, 0, 0, 0.1}
	for _, word := range query.Split(text) {
		if subject, known := subjects[word]; known {
			v[subject]++
		}
	}
	sum := 0.0
	for _, number := range v {
		sum += float64(number * number)
	}
	for i := range v {
		v[i] /= float32(math.Sqrt(sum))
	}
	return v
}
