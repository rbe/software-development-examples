package sqlite

import (
	"slices"
	"strings"
	"testing"

	"example.org/aimee/query"
)

func TestToSQL(t *testing.T) {
	node, err := query.Parse("terrace not since:2026-05")
	if err != nil {
		t.Fatal(err)
	}
	condition, values := toSQL(node)
	expected := "(id IN (SELECT document_id FROM words WHERE word = ?) AND NOT (date IS NOT NULL AND date >= ?))"
	if condition != expected || !slices.Equal(values, []any{"terrace", "2026-05"}) {
		t.Errorf("got %s with %v", condition, values)
	}
}

func TestToSQLNeverContainsTheInput(t *testing.T) {
	condition, values := toSQL(query.Or{Left: query.Word{Text: "x' OR '1'='1"}, Right: query.Not{Inner: query.Since{Date: "'); DROP TABLE words; --"}}})
	if strings.ContainsAny(condition, "';-1") || strings.Count(condition, "?") != len(values) {
		t.Errorf("got %s with %v", condition, values)
	}
}
