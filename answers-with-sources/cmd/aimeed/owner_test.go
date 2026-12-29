package main

import (
	"testing"

	"example.org/aimee/login"
)

func TestTheOwnerOfTheFolderIsNeverGuessed(t *testing.T) {
	noor, ben := login.User{ID: 1, Name: "noor"}, login.User{ID: 2, Name: "ben"}
	for _, c := range []struct {
		users []login.User
		name  string
		want  login.User // nobody means an error
	}{
		{nil, "", login.User{}},
		{[]login.User{noor}, "", noor},
		{[]login.User{noor}, "ben", login.User{}},
		{[]login.User{noor, ben}, "", login.User{}},
		{[]login.User{noor, ben}, "ben", ben},
	} {
		got, err := choose(c.users, c.name)
		if got != c.want || (err == nil) != (c.want != login.User{}) {
			t.Errorf("%v, %q: got %v, %v", c.users, c.name, got, err)
		}
	}
}
