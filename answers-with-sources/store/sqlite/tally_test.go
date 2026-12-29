package sqlite

import (
	"errors"
	"sync"
	"sync/atomic"
	"testing"

	"example.org/aimee/core"
)

func TestQuestionsAreOnlyCounted(t *testing.T) {
	s := empty(t)
	const day = "2026-05-14"
	var refused atomic.Int32
	var group sync.WaitGroup
	for range 20 {
		group.Go(func() {
			if err := s.Begin(day, 15); errors.Is(err, core.ErrEnough) {
				refused.Add(1)
			} else if err != nil {
				t.Error(err)
			}
		})
	}
	group.Wait()
	if refused.Load() != 5 {
		t.Errorf("refused %d of 20 with a limit of 15", refused.Load())
	}
	if err := s.Begin("2026-05-15", 0); !errors.Is(err, core.ErrEnough) {
		t.Errorf("with a limit of 0: %v", err)
	}
	if err := errors.Join(s.End(day, true, core.Cost{Read: 300, Written: 20}), s.End(day, false, core.Cost{Read: 200, Written: 5})); err != nil {
		t.Fatal(err)
	}
	var asked, answered, unknown, read, written int
	if err := s.db.QueryRow("SELECT asked, answered, unknown, read, written FROM questions WHERE day = ?", day).
		Scan(&asked, &answered, &unknown, &read, &written); err != nil {
		t.Fatal(err)
	}
	if got, want := [5]int{asked, answered, unknown, read, written}, [5]int{15, 1, 1, 500, 25}; got != want {
		t.Errorf("got %v, want %v", got, want)
	}
}
