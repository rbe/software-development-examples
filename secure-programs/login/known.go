package login

import (
	_ "embed"
	"slices"
	"strings"
	"unicode/utf8"
)

// The patterns and phrases with at least 15 characters among the 100,000 passwords that the
// British NCSC found most often in stolen lists. Names of people are left out. Copied from
// SecLists, https://github.com/danielmiessler/SecLists, Copyright (c) 2018 Daniel Miessler, MIT License.
//
//go:embed known.txt
var known string

// Known reports whether a password is one of the first that somebody would try for this user.
func Known(user, password string) bool {
	password = strings.ToLower(password)
	if slices.Contains(strings.Fields(known), password) {
		return true
	}
	rest := strings.ReplaceAll(password, "aimee", "")
	if user != "" {
		rest = strings.ReplaceAll(rest, strings.ToLower(user), "")
	}
	return utf8.RuneCountInString(rest) < 8 // little more than the names
}
