package fee

import "testing"

func TestLateFee(t *testing.T) {
	cases := []struct{ days, expected int }{
		{0, 0}, {14, 0}, {15, 50}, {23, 450}, {24, 500}, {25, 500},
	}
	for _, c := range cases {
		if got := lateFee(c.days); got != c.expected {
			t.Errorf("lateFee(%d) = %d, expected %d", c.days, got, c.expected)
		}
	}
}
