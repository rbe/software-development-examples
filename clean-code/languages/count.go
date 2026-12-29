package main

import "fmt"

func count(words []string, wanted string) int {
	found := 0
	for _, word := range words {
		if word == wanted {
			found++
		}
	}
	return found
}

func main() {
	words := []string{"key", "cellar", "key"}
	fmt.Printf("key: %d\n", count(words, "key"))
}
