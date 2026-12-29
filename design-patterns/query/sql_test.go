package query

import (
	"slices"
	"strings"
	"testing"
)

func TestToSQL(t *testing.T) {
	node, err := Parse("terrace not since:2026-05")
	if err != nil {
		t.Fatal(err)
	}
	condition, values := ToSQL(node)
	expected := "(id IN (SELECT document_id FROM words WHERE word = ?) AND NOT (date IS NOT NULL AND date >= ?))"
	if condition != expected || !slices.Equal(values, []any{"terrace", "2026-05"}) {
		t.Errorf("got %s with %v", condition, values)
	}
}

func TestToSQLNeverContainsTheInput(t *testing.T) {
	condition, values := ToSQL(Or{Word{"x' OR '1'='1"}, Not{Since{"'); DROP TABLE words; --"}}})
	if strings.ContainsAny(condition, "';-1") || strings.Count(condition, "?") != len(values) {
		t.Errorf("got %s with %v", condition, values)
	}
}
