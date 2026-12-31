package query

import "testing"

func TestLookAtTokens(t *testing.T) {
	found, err := tokens("terrace and not winter since:2026-05")
	if err != nil {
		t.Fatal(err)
	}
	for _, piece := range found {
		t.Logf("%+v", piece)
	}
}

func TestLookAtTree(t *testing.T) {
	node, err := Parse("terrace and not winter since:2026-05")
	if err != nil {
		t.Fatal(err)
	}
	t.Log(node)
}
