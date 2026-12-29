package main

import (
	_ "embed"
	"log"
	"net/http"
	"os"
	"time"
	_ "time/tzdata" // the image has no list of time zones, and Windows has none either
)

//go:embed bread.txt
var breadText string

func main() {
	steps, err := ReadSteps(breadText)
	if err != nil {
		log.Fatal("bread.txt: ", err)
	}
	zone, err := time.LoadLocation(setting("BREAD_ZONE", "Europe/Berlin"))
	if err != nil {
		log.Fatal(err)
	}
	address := setting("BREAD_LISTEN", "127.0.0.1:8085")
	server := http.Server{Addr: address, Handler: NewPage(steps, zone, time.Now), ReadHeaderTimeout: 5 * time.Second}
	log.Print("Listening on http://", address)
	log.Fatal(server.ListenAndServe())
}

// setting returns a variable of the environment, or what is usual.
func setting(name, usual string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return usual
}
