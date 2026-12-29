package main

import "fmt"

func tally(t []string, w string, flag bool) int {
	c := 0
	for i := 0; i < len(t); i++ {
	  if t[i]==w { c = c+1 }
	}
	if flag == true { return c } else { return len(t) }
}

func main() {
	t := []string{"key", "cellar", "key"}
	fmt.Printf("%s: %d\n", "key", tally(t, "key", true), len(t))
}
