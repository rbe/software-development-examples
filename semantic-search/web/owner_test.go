package web

import (
	"net/http"
	"net/http/cookiejar"
	"strings"
	"testing"
)

const ben = "ben likes sleeping in" // his password

// Every door is tried with a login that is valid, but for the wrong person.
func TestNobodyReachesSomebodyElsesNote(t *testing.T) {
	address, browser, notes := start(t, nil)
	if err := notes.SetUser("ben", ben); err != nil {
		t.Fatal(err)
	}
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	name, err := inside(notes).Add(noor, "Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	jar, _ := cookiejar.New(nil)
	other := &http.Client{Jar: jar}
	status, body := post(t, other, address+"/login", "name", "ben", "password", ben)
	want(t, "ben logs in", status, body, 200, "Log out ben")

	for _, door := range []struct{ method, path string }{
		{"GET", "/note/NAME"}, {"GET", "/notes/NAME"}, {"POST", "/note/NAME/delete"},
	} {
		try := func(name string) (int, string) {
			path := address + strings.Replace(door.path, "NAME", name, 1)
			if door.method == "POST" {
				return post(t, other, path)
			}
			return get(t, other, path)
		}
		status, body := try(name)
		want(t, door.path, status, body, 404, "no note with this name")
		// Ben must not even learn that the note exists.
		if none, same := try("nothing.txt"); none != status || same != body {
			t.Errorf("%s: the answer for a missing note is %d %s", door.path, none, same)
		}
	}
	status, body = get(t, other, address+"/?q=ladder")
	want(t, "page", status, body, 200, "Notes found: 0")
	status, body = get(t, other, address+"/search?q=ladder")
	want(t, "interface", status, body, 200, `"hits":[]`)
	status, body = post(t, other, address+"/new", "title", "Ladder", "text", "I need one.")
	want(t, "the name is not taken", status, body, 200, name+"/delete")

	// The counter-check: the owner still can do all of it.
	status, body = get(t, browser, address+"/notes/"+name)
	want(t, "the owner reads", status, body, 200, "In the shed.")
	post(t, browser, address+"/note/"+name+"/delete")
	status, body = post(t, other, address+"/undo")
	want(t, "ben brings back what noor deleted", status, body, 404, "nothing to bring back")
	status, body = post(t, browser, address+"/undo")
	want(t, "the owner brings it back", status, body, 200, "In the shed.")
}

func TestLogoutForgetsTheDeletedNote(t *testing.T) {
	address, browser, notes := start(t, nil)
	name, err := inside(notes).Add(noor, "Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	post(t, browser, address+"/note/"+name+"/delete")
	post(t, browser, address+"/logout")
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	status, body := post(t, browser, address+"/undo")
	want(t, "undo", status, body, 404, "nothing to bring back")
}
