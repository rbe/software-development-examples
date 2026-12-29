// aimee-bill estimates what a plan costs in a month, before anything is ordered:
//
//	aimee-bill PRICES PLAN LIMIT
//
// It ends with an error if the worst month costs more than the limit.
package main

import (
	"fmt"
	"log"
	"os"
	"text/tabwriter"
)

func main() {
	log.SetFlags(0)
	if len(os.Args) != 4 {
		log.Fatal("Usage: aimee-bill PRICES PLAN LIMIT")
	}
	priceList, err := os.ReadFile(os.Args[1])
	if err != nil {
		log.Fatal(err)
	}
	planned, err := os.ReadFile(os.Args[2])
	if err != nil {
		log.Fatal(err)
	}
	prices, err := Prices(string(priceList))
	if err != nil {
		log.Fatalf("%s: %v", os.Args[1], err)
	}
	plan, err := Plan(string(planned))
	if err != nil {
		log.Fatalf("%s: %v", os.Args[2], err)
	}
	limit, err := micro(os.Args[3])
	if err != nil {
		log.Fatal(err)
	}
	usual, worst, err := Total(prices, plan)
	if err != nil {
		log.Fatal(err)
	}

	table := tabwriter.NewWriter(os.Stdout, 0, 0, 2, ' ', tabwriter.AlignRight)
	fmt.Fprintln(table, "usual\tworst\t")
	for _, p := range plan {
		price := prices[p.Item]
		fmt.Fprintf(table, "%s\t%s\t  %s\n", money(price.Cost(p.Usual)), money(price.Cost(p.Worst)), p.Item)
	}
	fmt.Fprintf(table, "%s\t%s\t  per month\n", money(usual), money(worst))
	table.Flush()
	if worst > limit {
		log.Fatalf("The worst month is above your limit of %s", money(limit))
	}
}
