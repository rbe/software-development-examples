//go:build ignore

// practice runs the identity provider for practice and prints every request that it gets.
package main

import (
	"encoding/json"
	"fmt"
	"log"
	"maps"
	"net/http"
	"slices"

	"example.org/aimee/trials/provider"
)

func main() {
	p, err := provider.New("http://localhost:9000", "aimee", "practice-secret", "http://127.0.0.1:8080/login/back")
	if err != nil {
		log.Fatal(err)
	}
	p.Change = func(claims map[string]any) {
		text, _ := json.MarshalIndent(claims, "    ", "  ")
		fmt.Println("    ID token:", string(text))
	}
	handler := p.Handler()
	log.Fatal(http.ListenAndServe("localhost:9000", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		fmt.Println(r.Method, r.URL)
		if r.URL.Path == "/token" {
			r.ParseForm()
			for _, name := range slices.Sorted(maps.Keys(r.PostForm)) {
				fmt.Printf("    %s = %s\n", name, r.PostForm.Get(name))
			}
		}
		handler.ServeHTTP(w, r)
	})))
}
