// One solution of the exercise, part D: parse_price from price.py in Go.
package main

import (
	"fmt"
	"os"
	"strconv"
)

func parsePrice(text string) (int, error) {
	price, err := strconv.Atoi(text)
	if err != nil {
		return 0, fmt.Errorf("not a price: %w", err)
	}
	if price < 0 {
		return 0, fmt.Errorf("not a price: %d is less than 0", price)
	}
	return price, nil
}

func main() {
	for _, text := range os.Args[1:] {
		price, err := parsePrice(text)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			continue
		}
		fmt.Println("Price:", price)
	}
}
