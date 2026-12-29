package importer

import "testing"

func TestEntry(t *testing.T) {
	for _, c := range []struct{ line, key, value string }{
		{`title: "Raised beds: the plan"`, "title", "Raised beds: the plan"},
		{"tags: garden", "tags", "garden"},
		{`title: "`, "title", `"`},
	} {
		if key, value := entry(c.line); key != c.key || value != c.value {
			t.Errorf("%s: got %q, %q", c.line, key, value)
		}
	}
}
