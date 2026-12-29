package main

import (
	"fmt"
	"log"
	"os"
	"strconv"
)

func main() {
	number, err := strconv.Atoi(os.Args[1])
	if err != nil {
		log.Fatal(err)
	}

	days := int32(number)
	milliseconds := days * 24 * 60 * 60 * 1000
	fmt.Println(days, "days =", milliseconds, "milliseconds")
}
