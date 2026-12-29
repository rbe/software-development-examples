package main

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"os"
	"strings"
	"time"

	"example.org/aimee/store/sqlite"
)

// copyTo is "aimeed copy". It writes a whole and consistent copy of the database, while aimeed goes on working.
// The file in between is in the temporary folder, which is empty again with the next start of a container.
func copyTo(out io.Writer, database string) error {
	notes, err := sqlite.Open(database, time.Now)
	if err != nil {
		return err
	}
	defer notes.Close()
	file, err := os.CreateTemp("", "aimee-*.db")
	if err != nil {
		return err
	}
	defer os.Remove(file.Name())
	defer file.Close()
	if err := notes.CopyTo(file.Name()); err != nil {
		return err
	}
	_, err = io.Copy(out, file)
	return err
}

// printDeleted is "aimeed deleted": the numbers of all notes that were deleted, one in each line.
func printDeleted(out io.Writer, database string) error {
	notes, err := sqlite.Open(database, time.Now)
	if err != nil {
		return err
	}
	defer notes.Close()
	keys, err := notes.Deleted()
	for _, key := range keys {
		fmt.Fprintln(out, key)
	}
	return err
}

// forgetAgain is "aimeed forget": it deletes from an old copy what was deleted after it was made.
func forgetAgain(in io.Reader, database string) error {
	var keys []string
	for lines := bufio.NewScanner(in); lines.Scan(); {
		keys = append(keys, strings.TrimSpace(lines.Text()))
	}
	if _, err := os.Stat(database); err != nil {
		return err // Open would make an empty one
	}
	notes, err := sqlite.Open(database, time.Now)
	if err != nil {
		return err
	}
	gone, err := notes.Forget(keys)
	number, problem := notes.Len()
	if err := errors.Join(err, problem, notes.Close()); err != nil {
		return err
	}
	fmt.Printf("The copy is whole: %d notes, and %d deleted again\n", number, gone)
	return nil
}
