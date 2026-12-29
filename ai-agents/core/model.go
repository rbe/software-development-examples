package core

import (
	"context"
	"errors"
)

// Model is a language model, on this computer or rented. If there is no usable answer, the error is ErrNoModel.
// It remembers nothing from one question to the next.
type Model interface {
	// Answer drafts an answer to a question from these notes and nothing else.
	Answer(ctx context.Context, question string, notes []Note) (Draft, Cost, error)
	// Query turns a question that names a time into a query, seen from today, a day such as 2026-05-14.
	// For any other question, it is empty.
	Query(ctx context.Context, question, today string) (string, Cost, error)
}

// Draft is what a model claims. Nothing in it is certain until it has been checked.
type Draft struct {
	Answer  string
	Sources []Claim
}

// Claim says that these words stand in the note with this number, counted from 1.
type Claim struct {
	Note  int
	Quote string
}

// Cost counts tokens. Services charge for those that a model reads and for those that it writes.
type Cost struct{ Read, Written int }

func (c *Cost) add(more Cost) { c.Read, c.Written = c.Read+more.Read, c.Written+more.Written }

// Tally counts questions. It learns neither what was asked nor by whom.
type Tally interface {
	// Begin counts a question on this day. The error is ErrEnough if there were already limit of them.
	Begin(day string, limit int) error
	// End adds how it went.
	End(day string, known bool, cost Cost) error
}

// ErrNoModel says that there is no usable answer from the model. The notes can still be shown.
var ErrNoModel = errors.New("the language model gives no answer at the moment")

// ErrEnough says that the limit for today is reached.
var ErrEnough = errors.New("no more questions today, the limit is reached")
