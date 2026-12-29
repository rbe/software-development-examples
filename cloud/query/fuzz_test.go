package query

import (
	"reflect"
	"testing"
)

// The tree, printed and read again, must be the same tree.
func FuzzParse(f *testing.F) {
	f.Add("terrace and not winter")
	f.Add("(café or garden) since:2026-05")
	f.Fuzz(func(t *testing.T, text string) {
		node, err := Parse(text)
		if err != nil {
			return // a query may be refused
		}
		again, err := Parse(node.String())
		if err != nil {
			t.Fatalf("Parse(%q) = %s, which is refused: %v", text, node, err)
		}
		if !reflect.DeepEqual(again, node) {
			t.Fatalf("Parse(%q) = %#v, then %#v", text, node, again)
		}
	})
}
