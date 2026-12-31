package main

import (
	"slices"
	"testing"
)

func TestUnique(t *testing.T) {
	cases := []struct{ words, expected []string }{
		{[]string{"rain", "beans", "rain", "roses", "beans"}, []string{"rain", "beans", "roses"}},
		{[]string{"hail"}, []string{"hail"}},
		{[]string{"snow", "snow", "snow"}, []string{"snow"}},
		{nil, nil},
	}
	for _, c := range cases {
		if found := unique(c.words); !slices.Equal(found, c.expected) {
			t.Errorf("unique(%q) = %q, expected %q", c.words, found, c.expected)
		}
	}
}
