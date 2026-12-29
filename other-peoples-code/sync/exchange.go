package sync

import (
	"context"
	"fmt"
	"maps"
	"slices"
	"time"
)

// Peer is another device, however it is reached. Every call can fail, and then nobody knows
// whether the other side has done its part.
type Peer interface {
	States(ctx context.Context) (map[string]State, error)
	Fetch(ctx context.Context, name string) (Change, error)
	Deliver(ctx context.Context, change Change) (Outcome, error)
}

// Report says what an exchange has done.
type Report struct {
	Fetched, Delivered, Conflicts int
	LeftOut                       error // the notes here that cannot be read
}

func (r Report) String() string {
	return fmt.Sprintf("fetched %d, delivered %d, conflicts %d", r.Fetched, r.Delivered, r.Conflicts)
}

// Exchange brings both sides to the same state. If it fails half-way, everything that arrived
// stays, and the next exchange does the rest.
func (r *Replica) Exchange(ctx context.Context, other Peer) (Report, error) {
	var report Report
	theirs, err := other.States(ctx)
	if err != nil {
		return report, err
	}
	mine, _, err := r.States()
	if err != nil {
		return report, err
	}
	for _, name := range slices.Sorted(maps.Keys(theirs)) {
		if mine[name].Covers(theirs[name]) {
			continue
		}
		change, err := other.Fetch(ctx, name)
		if err != nil {
			return report, err
		}
		outcome, err := r.Receive(change)
		if err != nil {
			return report, err
		}
		report.Fetched++
		if outcome == Conflict {
			report.Conflicts++
		}
	}
	if mine, report.LeftOut, err = r.States(); err != nil {
		return report, err
	}
	for _, name := range slices.Sorted(maps.Keys(mine)) {
		if theirs[name].Covers(mine[name]) {
			continue
		}
		change, err := r.Get(name)
		if err != nil {
			return report, err
		}
		if _, err := other.Deliver(ctx, change); err != nil {
			return report, err
		}
		report.Delivered++
	}
	return report, nil
}

// Wait returns how long to wait after a number of failures in a row: a random part of 1 s, 2 s, 4 s,
// and so on, up to 5 minutes. chance is a random number from 0 to 1.
func Wait(failures int, chance float64) time.Duration {
	longest := min(5*time.Minute, time.Second<<min(failures-1, 20))
	return time.Duration(chance * float64(longest))
}
