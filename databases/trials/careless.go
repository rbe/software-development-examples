// Faulty on purpose: it pastes the title into the command.
package main

import (
	"database/sql"
	"fmt"
	"log"
	"os"

	_ "modernc.org/sqlite"
)

func main() {
	log.SetFlags(0)
	if len(os.Args) != 3 {
		log.Fatal("Usage: go run trials/careless.go DATABASE TITLE")
	}
	db, err := sql.Open("sqlite", os.Args[1])
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()

	command := "SELECT name FROM documents WHERE title = '" + os.Args[2] + "'"
	fmt.Println(command)
	rows, err := db.Query(command)
	if err != nil {
		log.Fatal(err)
	}
	defer rows.Close()
	found := 0
	for rows.Next() {
		var name string
		if err := rows.Scan(&name); err != nil {
			log.Fatal(err)
		}
		found++
	}
	if err := rows.Err(); err != nil {
		log.Fatal(err)
	}
	fmt.Println("Found:", found)
}
