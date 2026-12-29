// Package measure counts what happens in Aimee, and writes the numbers in the text format of Prometheus,
// which most collectors read. No label may name a person or a note.
package measure

import (
	"fmt"
	"io"
	"maps"
	"slices"
	"sync"
	"time"
)

// Kind is one metric. Its counts have labels such as `status="200"`, or "" for none.
type Kind struct {
	Name, Help string
	limits     []float64 // in seconds, for a distribution
}

// What Aimee counts. A counter only grows, and starts from 0 with the program.
var (
	Requests  = Kind{Name: "aimee_requests_total", Help: "Answered requests"}
	Seconds   = Kind{Name: "aimee_request_seconds", Help: "How long the answers took", limits: []float64{0.1, 0.5, 2, 10, 60}}
	Questions = Kind{Name: "aimee_questions_total", Help: "Questions to the language model, by result"}
	Tokens    = Kind{Name: "aimee_tokens_total", Help: "Tokens that the language model has read and written"}
	all       = []Kind{Requests, Seconds, Questions, Tokens}
)

// Numbers holds the counts. Several goroutines may use it at once.
type Numbers struct {
	lock   sync.Mutex
	counts map[string]map[string]float64 // name of the line, labels, value
}

func New() *Numbers { return &Numbers{counts: map[string]map[string]float64{}} }

// Add adds to one count.
func (n *Numbers) Add(kind Kind, labels string, by int) {
	n.lock.Lock()
	defer n.lock.Unlock()
	n.add(kind.Name, labels, float64(by))
}

func (n *Numbers) add(name, labels string, by float64) {
	if n.counts[name] == nil {
		n.counts[name] = map[string]float64{}
	}
	n.counts[name][labels] += by
}

// Took puts a time into a distribution: into each bucket whose limit it does not exceed.
func (n *Numbers) Took(kind Kind, took time.Duration) {
	n.lock.Lock()
	defer n.lock.Unlock()
	for _, limit := range kind.limits {
		if took.Seconds() <= limit {
			n.add(kind.Name+"_bucket", fmt.Sprintf(`le="%g"`, limit), 1)
		} else {
			n.add(kind.Name+"_bucket", fmt.Sprintf(`le="%g"`, limit), 0)
		}
	}
	n.add(kind.Name+"_bucket", `le="+Inf"`, 1)
	n.add(kind.Name+"_sum", "", took.Seconds())
	n.add(kind.Name+"_count", "", 1)
}

// Write writes all numbers.
func (n *Numbers) Write(w io.Writer) {
	n.lock.Lock()
	defer n.lock.Unlock()
	for _, kind := range all {
		what, names := "counter", []string{kind.Name}
		if kind.limits != nil {
			what, names = "histogram", []string{kind.Name + "_bucket", kind.Name + "_sum", kind.Name + "_count"}
		}
		fmt.Fprintf(w, "# HELP %s %s\n# TYPE %s %s\n", kind.Name, kind.Help, kind.Name, what)
		for _, name := range names {
			sorted := slices.Sorted(maps.Keys(n.counts[name]))
			if name == kind.Name+"_bucket" && len(sorted) > 0 { // these go by size
				sorted = nil
				for _, limit := range kind.limits {
					sorted = append(sorted, fmt.Sprintf(`le="%g"`, limit))
				}
				sorted = append(sorted, `le="+Inf"`)
			}
			for _, labels := range sorted {
				if labels == "" {
					fmt.Fprintf(w, "%s %g\n", name, n.counts[name][labels])
				} else {
					fmt.Fprintf(w, "%s{%s} %g\n", name, labels, n.counts[name][labels])
				}
			}
		}
	}
}
