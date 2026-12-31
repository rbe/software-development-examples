// Exercise, part D: parse_price from price.py in Go.
package main

import (
	"fmt"
	"os"
)

func parsePrice(text string) (int, error) {
	// Your lines come here. Until then, everything costs nothing.
	return 0, nil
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
