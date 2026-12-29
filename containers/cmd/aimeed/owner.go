package main

import (
	"errors"
	"fmt"

	"example.org/aimee/login"
	"example.org/aimee/store/sqlite"
)

// folderOwner returns the user to whom the folder of notes belongs.
func folderOwner(notes *sqlite.Store, name string) (login.User, error) {
	users, err := notes.Users()
	if err != nil {
		return login.User{}, err
	}
	return choose(users, name)
}

// choose does not guess: without a name, there must be exactly one user.
func choose(users []login.User, name string) (login.User, error) {
	if len(users) == 0 {
		return login.User{}, errors.New("nobody can log in yet, make a user first: aimeed user NAME")
	}
	if name == "" && len(users) == 1 {
		return users[0], nil
	}
	for _, user := range users {
		if user.Name == name {
			return user, nil
		}
	}
	if name == "" {
		return login.User{}, errors.New("AIMEE_OWNER must say which user the folder of notes belongs to")
	}
	return login.User{}, fmt.Errorf("AIMEE_OWNER: there is no user %q", name)
}
