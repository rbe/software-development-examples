package measure

import (
	"strings"
	"testing"
	"time"
)

func TestWrite(t *testing.T) {
	n := New()
	n.Add(Requests, `status="200"`, 1)
	n.Add(Requests, `status="200"`, 1)
	n.Took(Seconds, 300*time.Millisecond)
	n.Took(Seconds, 90*time.Second)
	var text strings.Builder
	n.Write(&text)
	for _, line := range []string{
		"# TYPE aimee_requests_total counter\naimee_requests_total{status=\"200\"} 2\n",
		"# TYPE aimee_request_seconds histogram\n",
		`aimee_request_seconds_bucket{le="0.1"} 0`, `aimee_request_seconds_bucket{le="0.5"} 1`,
		`aimee_request_seconds_bucket{le="60"} 1`, `aimee_request_seconds_bucket{le="+Inf"} 2`,
		"aimee_request_seconds_sum 90.3\naimee_request_seconds_count 2\n",
	} {
		if !strings.Contains(text.String(), line) {
			t.Errorf("missing: %s\nin:\n%s", line, text.String())
		}
	}
}
