//go:build ignore

// stranger is FAULTY ON PURPOSE. It shows two attacks, only against your own computer.
package main

import (
	"fmt"
	"log"
	"net/http"
)

const trap = `<!doctype html>
<title>You have won!</title>
<form action="http://127.0.0.1:8080/new" method="post">
<input type="hidden" name="title" value="Pay the stranger">
<input type="hidden" name="text" value="Today.">
<button>Collect your prize</button>
</form>`

func main() {
	// A page that pastes the query into its HTML
	http.HandleFunc("/echo", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		fmt.Fprintf(w, "<h1>You searched for %s</h1>", r.FormValue("q"))
	})
	// A page of somebody else, with a form that leads to your Aimee
	http.HandleFunc("/prize", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		fmt.Fprint(w, trap)
	})
	log.Fatal(http.ListenAndServe("localhost:8082", nil))
}
