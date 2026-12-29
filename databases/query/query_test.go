package query

import (
	"errors"
	"slices"
	"strings"
	"testing"
)

func TestTree(t *testing.T) {
	cases := []struct{ text, expected string }{
		{"terrace", "terrace"},
		{"Terrace, WINTER?", "(terrace and winter)"},
		{"terrace and not winter", "(terrace and (not winter))"},
		{"terrace not winter since:2026-05", "((terrace and (not winter)) and since:2026-05)"},
		{"not not terrace", "(not (not terrace))"},
		{"Straße before:2026-05-14", "(strasse and before:2026-05-14)"},
		{"open 9:30", "(open and 9:30)"},
	}
	for _, c := range cases {
		node, err := Parse(c.text)
		if err != nil {
			t.Errorf("Parse(%q): %v", c.text, err)
			continue
		}
		if got := node.String(); got != c.expected {
			t.Errorf("Parse(%q) = %s, expected %s", c.text, got, c.expected)
		}
	}
}

func TestMistakes(t *testing.T) {
	cases := []struct {
		text     string
		position int
		message  string
	}{
		{"", 1, "ends here"},
		{"terrace and", 12, "ends here"},
		{"terrace and and winter", 13, `found "and"`},
		{"terrace since:2026-13", 15, "is not a date"},
		{"terrace since:", 15, "is not a date"},
		{"café sinse:2026-05", 6, "I do not know"},
		{"terrace !!", 9, "no letter"},
		{strings.Repeat("not ", 300) + "terrace", 1001, "at most 1000"},
	}
	for _, c := range cases {
		_, err := Parse(c.text)
		var mistake *Error
		if !errors.As(err, &mistake) {
			t.Errorf("Parse(%q) found no mistake", c.text)
			continue
		}
		if mistake.Position != c.position || !strings.Contains(mistake.Message, c.message) {
			t.Errorf("Parse(%q): %v, expected character %d: ...%s...", c.text, err, c.position, c.message)
		}
	}
}

func TestMatch(t *testing.T) {
	garden := NewNote("2026-05-14", "Beer garden\n\nThe terrace is by the river.")
	noDate := NewNote("", "A list of terrace plants")
	cases := []struct {
		text     string
		note     Note
		expected bool
	}{
		{"terrace", garden, true},
		{"terrace winter", garden, false},
		{"terrace not winter", garden, true},
		{"not terrace", garden, false},
		{"since:2026-05", garden, true},
		{"before:2026-05", garden, false},
		{"since:2026-06", garden, false},
		{"before:2026-06", garden, true},
		{"since:2026-05-14", garden, true},
		{"before:2026-05-14", garden, false},
		{"since:2026-05", noDate, false},
		{"before:2026-05", noDate, false},
	}
	for _, c := range cases {
		node, err := Parse(c.text)
		if err != nil {
			t.Errorf("Parse(%q): %v", c.text, err)
			continue
		}
		if got := Match(node, c.note); got != c.expected {
			t.Errorf("%s on the note of %q = %v, expected %v", node, c.note.Date, got, c.expected)
		}
	}
}

func TestSplit(t *testing.T) {
	got := Split("Straße, don't ... CAFÉ!")
	if expected := []string{"strasse", "don't", "café"}; !slices.Equal(got, expected) {
		t.Errorf("got %q, expected %q", got, expected)
	}
}
