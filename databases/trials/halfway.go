// Swaps a violin in school.db and breaks off in the middle, with or without a transaction.
package main

import (
	"database/sql"
	"fmt"
	"log"
	"os"

	_ "modernc.org/sqlite"
)

// Both *sql.DB and *sql.Tx can carry out commands.
type executor interface {
	Exec(command string, values ...any) (sql.Result, error)
}

func swap(on executor) error {
	_, err := on.Exec("UPDATE loans SET returned = ? WHERE instrument_id = ? AND returned IS NULL", "2026-10-05", 1)
	if err != nil {
		return err
	}
	if os.Getenv("BREAK") != "" {
		fmt.Println("The power fails.")
		os.Exit(1)
	}
	_, err = on.Exec("INSERT INTO loans (instrument_id, family_id, since) VALUES (?, ?, ?)", 2, 2, "2026-10-05")
	return err
}

func together(db *sql.DB) error {
	tx, err := db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback()
	if err := swap(tx); err != nil {
		return err
	}
	return tx.Commit()
}

func main() {
	log.SetFlags(0)
	db, err := sql.Open("sqlite", "file:school.db?_pragma=foreign_keys(1)")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()

	if len(os.Args) == 2 && os.Args[1] == "together" {
		err = together(db)
	} else {
		err = swap(db)
	}
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("Swapped.")
}
