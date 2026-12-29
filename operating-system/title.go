// Print the first line of every file that is named on the command line.
package main

import (
	"fmt"
	"os"
	"strings"
	"unicode/utf8"
)

func title(path string) (string, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	if !utf8.Valid(data) {
		return "", fmt.Errorf("read %s: not UTF-8", path)
	}
	first, _, _ := strings.Cut(string(data), "\n")
	return strings.TrimSpace(first), nil
}

func main() {
	for _, path := range os.Args[1:] {
		line, err := title(path)
		if err != nil {
			fmt.Fprintln(os.Stderr, "Skipped:", err)
			continue
		}
		fmt.Println(line)
	}
}
