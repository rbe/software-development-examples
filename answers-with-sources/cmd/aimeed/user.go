package main

import (
	"bufio"
	"errors"
	"fmt"
	"os"
	"strings"
	"time"
	"unicode/utf8"

	"golang.org/x/term"

	"example.org/aimee/login"
	"example.org/aimee/store/sqlite"
)

const shortest = 15 // characters

// setUser makes a user, or changes the password of an old one: aimeed user NAME
func setUser(database, name string) error {
	fmt.Printf("Password for %s, at least %d characters: ", name, shortest)
	password, err := readPassword()
	fmt.Println()
	if err != nil {
		return err
	}
	if n := utf8.RuneCountInString(password); n < shortest {
		return fmt.Errorf("the password has only %d characters", n)
	}
	if login.Known(name, password) {
		return errors.New("this password is on a list that attackers try first")
	}
	notes, err := sqlite.Open(database, time.Now)
	if err != nil {
		return err
	}
	if err := errors.Join(notes.SetUser(name, password), notes.Close()); err != nil {
		return err
	}
	fmt.Printf("%s can log in now.\n", name)
	return nil
}

// readPassword does not show what is typed.
func readPassword() (string, error) {
	keyboard := int(os.Stdin.Fd())
	if term.IsTerminal(keyboard) {
		typed, err := term.ReadPassword(keyboard)
		return string(typed), err
	}
	line, err := bufio.NewReader(os.Stdin).ReadString('\n')
	return strings.TrimRight(line, "\r\n"), err
}
