package main

import (
	"slices"
	"testing"
)

func TestRegularsFast(t *testing.T) {
	cases := []struct{ visits, expected []string }{
		{[]string{"Bo", "Ada", "Ada", "Bo", "Cem", "Ada", "Bo"}, []string{"Bo", "Ada"}},
		{[]string{"Ada", "Ada"}, nil},
		{[]string{"Cem", "Cem", "Cem", "Cem"}, []string{"Cem"}},
		{nil, nil},
	}
	for _, c := range cases {
		// Several times, because the order of a map in Go changes from walk to walk.
		for range 20 {
			if found := regularsFast(c.visits); !slices.Equal(found, c.expected) {
				t.Errorf("regularsFast(%q) = %q, expected %q", c.visits, found, c.expected)
				break
			}
		}
	}
}
