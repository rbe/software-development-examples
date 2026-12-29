package web

import (
	"sync"
	"time"
)

const (
	free      = 5               // wrong attempts without a wait
	firstWait = 4 * time.Second // doubled after each further one
	longest   = time.Minute
	forget    = time.Hour // after this time without an attempt, counting starts again
)

// limiter counts wrong attempts. It keeps them in memory, so a restart forgets them.
type limiter struct {
	lock   sync.Mutex
	now    func() time.Time // the tests turn the clock
	counts map[string]*count
}

type count struct {
	wrong       int
	last, until time.Time
}

func newLimiter() *limiter {
	return &limiter{now: time.Now, counts: map[string]*count{}}
}

// take asks for one attempt. If the answer is not 0, there is none before that time has passed.
// The attempt counts as wrong until right is called, so many at the same moment gain nothing.
func (l *limiter) take(who string) time.Duration {
	l.lock.Lock()
	defer l.lock.Unlock()
	now := l.now()
	c := l.counts[who]
	if c == nil || now.Sub(c.last) > forget {
		c = &count{}
		l.counts[who] = c
	}
	if wait := c.until.Sub(now); wait > 0 {
		return wait
	}
	c.wrong++
	c.last = now
	if c.wrong >= free {
		c.until = now.Add(min(firstWait<<min(c.wrong-free, 10), longest))
	}
	return 0
}

// right takes the last attempt back, because it was a correct one.
func (l *limiter) right(who string) {
	l.lock.Lock()
	defer l.lock.Unlock()
	c := l.counts[who]
	c.wrong--
	c.until = time.Time{}
}
