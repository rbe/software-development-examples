package main

import (
	"fmt"
	"strconv"
	"strings"
)

// Price says what one unit costs, in millionths, and how many units are included.
type Price struct {
	Unit     string
	Micro    int64
	Included int64
}

// Cost returns the price of an amount in a month, in millionths.
func (p Price) Cost(amount int64) int64 {
	return max(0, amount-p.Included) * p.Micro
}

// Position is one line of a plan: how much a usual month needs, and how much the worst one could.
type Position struct {
	Item         string
	Usual, Worst int64
}

// Total adds up the whole plan, once for a usual month and once for the worst.
func Total(prices map[string]Price, plan []Position) (usual, worst int64, err error) {
	for _, p := range plan {
		price, known := prices[p.Item]
		if !known {
			return 0, 0, fmt.Errorf("no price for %q", p.Item)
		}
		usual += price.Cost(p.Usual)
		worst += price.Cost(p.Worst)
	}
	return usual, worst, nil
}

// micro reads an amount such as 0.00002 without a detour through floating-point numbers.
func micro(text string) (int64, error) {
	whole, part, _ := strings.Cut(text, ".")
	if whole == "" || len(part) > 6 {
		return 0, fmt.Errorf("%q is no amount with at most six decimal places", text)
	}
	number, err := strconv.ParseUint(whole+part+strings.Repeat("0", 6-len(part)), 10, 50)
	return int64(number), err
}

// money writes millionths as an amount with two decimal places, rounded up: a bill never surprises downwards.
func money(micro int64) string {
	cents := (micro + 9_999) / 10_000
	return fmt.Sprintf("%d.%02d", cents/100, cents%100)
}

// rows splits a file with tabs into its fields, without comments, empty lines and the heading.
func rows(text string, fields int) ([][]string, error) {
	var all [][]string
	for n, line := range strings.Split(strings.ReplaceAll(text, "\r\n", "\n"), "\n") {
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		row := strings.Split(line, "\t")
		if len(row) < fields {
			return nil, fmt.Errorf("line %d: %d fields expected, %d found", n+1, fields, len(row))
		}
		all = append(all, row)
	}
	if len(all) < 2 {
		return nil, fmt.Errorf("no lines below the heading")
	}
	return all[1:], nil
}

// Prices reads a price list: item, unit, price, included.
func Prices(text string) (map[string]Price, error) {
	all, err := rows(text, 4)
	prices := map[string]Price{}
	for _, row := range all {
		price, err := micro(row[2])
		if err != nil {
			return nil, err
		}
		included, err := strconv.ParseInt(row[3], 10, 50)
		if err != nil {
			return nil, err
		}
		prices[row[0]] = Price{row[1], price, included}
	}
	return prices, err
}

// Plan reads what is needed: item, usual, worst, and perhaps a reason, which is only for people.
func Plan(text string) ([]Position, error) {
	all, err := rows(text, 3)
	var plan []Position
	for _, row := range all {
		usual, err := strconv.ParseInt(row[1], 10, 50)
		if err != nil {
			return nil, err
		}
		worst, err := strconv.ParseInt(row[2], 10, 50)
		if err != nil {
			return nil, err
		}
		if usual < 0 || worst < usual {
			return nil, fmt.Errorf("%s: the worst month cannot be better than a usual one", row[0])
		}
		plan = append(plan, Position{row[0], usual, worst})
	}
	return plan, err
}
