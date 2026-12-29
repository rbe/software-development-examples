package core

import (
	"context"
	"errors"
	"testing"
	"testing/synctest"
	"time"
)

// slow needs an hour for each note, unless ctx ends.
type slow struct{ Embedder }

func (slow) Model(context.Context) (string, error) { return "slow", nil }

func (slow) Document(ctx context.Context, _, _ string) ([]Piece, error) {
	select {
	case <-ctx.Done():
		return nil, errors.Join(ErrNoMeaning, ctx.Err())
	case <-time.After(time.Hour):
		return []Piece{{}}, nil
	}
}

type three struct{ Vectors }

func (three) Unlearned(string) ([]Owned, error) { return make([]Owned, 3), nil }

func (three) Learned(Owned, string, []Piece) error { return nil }

func TestLearnStopsInTheMiddleOfANote(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		start := time.Now()
		ctx, cancel := context.WithTimeout(t.Context(), 90*time.Minute)
		defer cancel()
		number, err := Learn(ctx, slow{}, three{})
		if number != 1 || !errors.Is(err, context.DeadlineExceeded) || time.Since(start) != 90*time.Minute {
			t.Errorf("%d notes, %v, after %s", number, err, time.Since(start))
		}
	})
}
