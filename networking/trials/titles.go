// titles reads an answer of aimeed from standard input and shows the titles.
package main

import (
	"encoding/json"
	"fmt"
	"log"
	"os"
)

func main() {
	var answer struct {
		Hits []struct{ Source, Title string }
	}
	if err := json.NewDecoder(os.Stdin).Decode(&answer); err != nil {
		log.Fatal(err)
	}
	for _, hit := range answer.Hits {
		fmt.Printf("%q (%s)\n", hit.Title, hit.Source)
	}
}
