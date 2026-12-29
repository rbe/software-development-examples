package importer

import (
	"slices"
	"testing"
)

func TestSplitFrontMatter(t *testing.T) {
	front, body, err := splitFrontMatter("---\ntitle: Hedge\n---\nCut it.\n")
	if !slices.Equal(front, []string{"title: Hedge"}) || body != "Cut it.\n" || err != nil {
		t.Errorf("front matter: got %q, %q, %v", front, body, err)
	}
	front, body, err = splitFrontMatter("Before\n---\nAfter")
	if front != nil || body != "Before\n---\nAfter" || err != nil {
		t.Errorf("no front matter: got %q, %q, %v", front, body, err)
	}
	if _, _, err = splitFrontMatter("---\ntitle: Hedge"); err == nil {
		t.Error("no end: no error")
	}
}
