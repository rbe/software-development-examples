package sync

import "testing"

func TestIncludes(t *testing.T) {
	first := Version{"workshop": 1}
	newer := Version{"workshop": 1, "train": 3}
	workshop, train := Version{"workshop": 4}, Version{"workshop": 1, "train": 4}
	for _, c := range []struct {
		what string
		a, b Version
		want bool
	}{
		{"the newer text knows the first one", newer, first, true},
		{"the first one does not know the newer", first, newer, false},
		{"a text knows itself", newer, newer, true},
		{"everything knows nothing", first, Version{}, true},
		{"a conflict, seen from the workshop", workshop, train, false},
		{"a conflict, seen from the train", train, workshop, false},
	} {
		if got := c.a.Includes(c.b); got != c.want {
			t.Errorf("%s: %v includes %v: %v", c.what, c.a, c.b, got)
		}
	}
}
