package main

import (
	"maps"
	"testing"
)

func TestCountWords(t *testing.T) {
	got := countWords([]string{"Tea, tea and milk.", "No tea ?!"})
	want := map[string]int{"tea": 3, "and": 1, "milk": 1, "no": 1}
	if !maps.Equal(got, want) {
		t.Errorf("\ngot  %v\nwant %v", got, want)
	}
}
