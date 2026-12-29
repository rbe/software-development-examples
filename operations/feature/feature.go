// Package feature says which new parts of Aimee are switched on, and for whom.
package feature

import (
	"slices"
	"strings"
)

// Latest shows the newest notes on the empty search page. Once it has been on for everybody
// for a month, remove this switch and every question about it.
const Latest = "latest"

// Flags holds the users who have a feature, by the name of the feature.
type Flags map[string][]string

// Parse reads a setting such as "latest=fenna,ben" or "latest=all". Spaces separate features.
// A name that this version does not know is no mistake: after a rollback, that is normal.
func Parse(setting string) Flags {
	flags := Flags{}
	for _, entry := range strings.Fields(setting) {
		name, users, _ := strings.Cut(entry, "=")
		flags[name] = strings.Split(users, ",")
	}
	return flags
}

// On reports whether this user has the feature. What nobody has switched on is off.
func (f Flags) On(name, user string) bool {
	return slices.Contains(f[name], "all") || slices.Contains(f[name], user)
}
