package query

import (
	"errors"
	"testing"
)

func TestOrAndParentheses(t *testing.T) {
	cases := []struct{ text, expected string }{
		{"terrace or garden", "(terrace or garden)"},
		{"terrace or garden winter", "(terrace or (garden and winter))"},
		{"(terrace or garden) winter", "((terrace or garden) and winter)"},
		{"not (terrace or garden)", "(not (terrace or garden))"},
		{"a or b or c", "((a or b) or c)"},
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
		again, err := Parse(node.String())
		if err != nil || again.String() != node.String() {
			t.Errorf("%s does not survive a second Parse: %v, %v", node, again, err)
		}
	}
}

func TestMistakesWithParentheses(t *testing.T) {
	cases := []struct {
		text     string
		position int
	}{
		{"(terrace or garden", 1},
		{"terrace or garden)", 18},
		{"terrace ()", 10},
		{"or garden", 1},
	}
	for _, c := range cases {
		_, err := Parse(c.text)
		var mistake *Error
		if !errors.As(err, &mistake) || mistake.Position != c.position {
			t.Errorf("Parse(%q): %v, expected character %d", c.text, err, c.position)
		}
	}
}

func TestMatchOr(t *testing.T) {
	note := NewNote("2026-05-14", "The terrace is by the river.")
	for text, expected := range map[string]bool{
		"terrace or garden":        true,
		"garden or terrace":        true,
		"garden or winter":         false,
		"not (garden or terrace)":  false,
		"(garden or terrace) snow": false,
	} {
		node, err := Parse(text)
		if err != nil {
			t.Errorf("Parse(%q): %v", text, err)
		} else if got := Match(node, note); got != expected {
			t.Errorf("%s = %v, expected %v", node, got, expected)
		}
	}
}

func TestForeignInputStaysInItsPlace(t *testing.T) {
	input, err := Parse("terrace or bank")
	if err != nil {
		t.Fatal(err)
	}
	node := And{Not{Word{"bank"}}, input}
	if got, expected := node.String(), "((not bank) and (terrace or bank))"; got != expected {
		t.Errorf("got %s, expected %s", got, expected)
	}
}
