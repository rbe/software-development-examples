package main

import (
	"errors"
	"strconv"
	"testing"
)

func TestParsePrice(t *testing.T) {
	for text, want := range map[string]int{"240": 240, "0": 0} {
		price, err := parsePrice(text)
		if price != want || err != nil {
			t.Errorf("%q: got %d and the error %v", text, price, err)
		}
	}
	if _, err := parsePrice("-5"); err == nil {
		t.Error(`"-5": no error`)
	}
	if _, err := parsePrice("35 euros"); !errors.Is(err, strconv.ErrSyntax) {
		t.Errorf(`"35 euros": got the error %v, without the one from Atoi in it`, err)
	}
}
