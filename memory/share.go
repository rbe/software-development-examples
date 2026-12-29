// A number is copied. Two names for a list lead to the same values.
package main

import "fmt"

func main() {
	price := 35
	other := price
	other = 240

	drinks := []string{"tea", "water"}
	order := drinks
	order[0] = "coffee"
	fmt.Println(price, other, drinks, order)
}
