package main

import (
	"fmt"
)

func shorten(text string, length int) string {
	if len(text) <= length {
		return text
	}
	return text[:length-3] + "..."
}

func main() {
	fmt.Println(shorten("The soup needs less salt and more time.", 16))
	fmt.Println(shorten("Buy milk", 16))
	fmt.Println(shorten("Café by the station", 7))
	fmt.Println(shorten("Buy milk", 2))
}
