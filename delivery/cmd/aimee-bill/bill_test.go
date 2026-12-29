package main

import (
	"os"
	"testing"
)

func TestCost(t *testing.T) {
	traffic := Price{"GB", 80_000, 100}
	for amount, want := range map[int64]int64{0: 0, 100: 0, 101: 80_000, 32_400: 2_584_000_000} {
		if got := traffic.Cost(amount); got != want {
			t.Errorf("%d GB: %d, want %d", amount, got, want)
		}
	}
}

func TestMoney(t *testing.T) {
	for text, want := range map[string]string{"5": "5.00", "0.08": "0.08", "0.00002": "0.01", "1234.56": "1234.56"} {
		amount, err := micro(text)
		if err != nil || money(amount) != want {
			t.Errorf("%s: %s, %v, want %s", text, money(amount), err, want)
		}
	}
	for _, text := range []string{"", "-1", "1,5", "0.0000001", "free"} {
		if _, err := micro(text); err == nil {
			t.Errorf("%q is accepted as an amount", text)
		}
	}
}

func TestThePlanOfTheBook(t *testing.T) {
	read := func(name string) string {
		text, err := os.ReadFile("../../prices/" + name)
		if err != nil {
			t.Fatal(err)
		}
		return string(text)
	}
	plan, err := Plan(read("plan.tsv"))
	if err != nil {
		t.Fatal(err)
	}
	for name, want := range map[string][2]string{"by-use.tsv": {"6.80", "2590.80"}, "flat.tsv": {"9.01", "9.34"}} {
		prices, err := Prices(read(name))
		if err != nil {
			t.Fatal(err)
		}
		usual, worst, err := Total(prices, plan)
		if err != nil || money(usual) != want[0] || money(worst) != want[1] {
			t.Errorf("%s: %s and %s, %v, want %v", name, money(usual), money(worst), err, want)
		}
	}
}

func TestNothingIsLeftOutQuietly(t *testing.T) {
	if _, _, err := Total(nil, []Position{{"gold", 1, 1}}); err == nil {
		t.Error("an item without a price costs nothing")
	}
	for _, text := range []string{"", "item\tusual\tworst\n", "item\tusual\tworst\ndisk\t5\t1\n", "item\tusual\tworst\ndisk\tfive\t9\n"} {
		if _, err := Plan(text); err == nil {
			t.Errorf("%q is accepted as a plan", text)
		}
	}
}
