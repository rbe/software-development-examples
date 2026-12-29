// Package standin takes the place of a language model in the tests. It says what it is told to say.
package standin

import (
	"context"

	"example.org/aimee/core"
)

// Model is a core.Model. Got holds the notes from the last question.
type Model struct {
	Draft core.Draft
	Wish  string // the query that it writes
	Down  bool
	Got   []core.Note
	Asked int
}

var _ core.Model = (*Model)(nil)

func (m *Model) Answer(_ context.Context, _ string, notes []core.Note) (core.Draft, core.Cost, error) {
	m.Asked++
	m.Got = notes
	if m.Down {
		return core.Draft{}, core.Cost{}, core.ErrNoModel
	}
	return m.Draft, core.Cost{Read: 100, Written: 10}, nil
}

func (m *Model) Query(context.Context, string, string) (string, core.Cost, error) {
	if m.Down {
		return "", core.Cost{}, core.ErrNoModel
	}
	return m.Wish, core.Cost{Read: 50, Written: 5}, nil
}
