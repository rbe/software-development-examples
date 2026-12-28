// How many months until the telescope is paid for?
package main

import (
	"bufio"
	"fmt"
	"log"
	"os"
	"strconv"
)

func main() {
	input := bufio.NewScanner(os.Stdin)

	fmt.Print("Price: ")
	input.Scan()
	price, err := strconv.Atoi(input.Text())
	if err != nil {
		log.Fatal(err)
	}

	fmt.Print("Saved per month: ")
	input.Scan()
	monthly, err := strconv.Atoi(input.Text())
	if err != nil {
		log.Fatal(err)
	}

	// Without this check, the loop below may never end.
	if monthly <= 0 {
		log.Fatal("That way it takes forever.")
	}

	months := 0
	saved := 0
	for saved < price {
		saved += monthly
		months++
	}

	fmt.Println("Months:", months)
}
