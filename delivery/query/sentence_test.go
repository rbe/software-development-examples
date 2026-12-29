package query

import (
	"errors"
	"strings"
	"testing"
)

func TestSentence(t *testing.T) {
	for text, want := range map[string]string{
		"Where is the key, the KEY?": "(((where or is) or the) or key)",
		"not and or":                 "((not or and) or or)",
	} {
		node, err := Sentence(text)
		if err != nil || node.String() != want {
			t.Errorf("%q: got %v, %v, want %s", text, node, err, want)
		}
	}
	if node, err := Sentence(" ?! "); node != nil || err != nil {
		t.Errorf("no word: %v, %v", node, err)
	}
	var mistake *Error
	if _, err := Sentence(strings.Repeat("a", longest+1)); !errors.As(err, &mistake) {
		t.Errorf("too long: %v", err)
	}
}
