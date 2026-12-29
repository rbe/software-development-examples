package feature

import "testing"

func TestFlags(t *testing.T) {
	for _, c := range []struct {
		setting, user string
		on            bool
	}{
		{"", "fenna", false},
		{"latest", "fenna", false},
		{"latest=", "fenna", false},
		{"latest=fenna", "fenna", true},
		{"latest=fenna", "ben", false},
		{"latest=fenna,ben", "ben", true},
		{"latest=all", "ben", true},
		{"other=all  latest=fenna", "ben", false},
		{"other=all  latest=fenna", "fenna", true},
	} {
		if on := Parse(c.setting).On(Latest, c.user); on != c.on {
			t.Errorf("%q for %s: %v", c.setting, c.user, on)
		}
	}
}
