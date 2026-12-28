// Aimee, step 1: put one note into a text file.
package main

import (
	"bufio"
	"fmt"
	"log"
	"os"
)

func main() {
	fmt.Println("What should I remember?")
	fmt.Print("> ")

	input := bufio.NewScanner(os.Stdin)
	input.Scan()
	note := input.Text()

	file, err := os.OpenFile("notes.txt", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o644)
	if err != nil {
		log.Fatal(err)
	}
	defer file.Close()

	_, err = fmt.Fprintln(file, note)
	if err != nil {
		log.Fatal(err)
	}

	fmt.Println("Noted:", note)
}
