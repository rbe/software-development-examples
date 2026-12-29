package web

import (
	"strings"
	"testing"
)

func TestDeleteAndBringBack(t *testing.T) {
	address, browser, notes := start(t, nil)
	name, err := inside(notes).Add(noor, "Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	post(t, browser, address+"/note/"+name+"/delete") // without a login
	if _, err := notes.Get(noor, name); err != nil {
		t.Fatal("a stranger deleted a note")
	}

	post(t, browser, address+"/login", "name", "noor", "password", secret)
	status, body := post(t, browser, address+"/undo")
	want(t, "nothing to undo", status, body, 404, "nothing to bring back")
	status, body = post(t, browser, address+"/note/"+name+"/delete")
	want(t, "delete", status, body, 200, "Bring back: Ladder")
	status, body = get(t, browser, address+"/note/"+name)
	want(t, "after the deletion", status, body, 404, "no note")
	status, body = post(t, browser, address+"/undo")
	want(t, "undo", status, body, 200, "In the shed.")
	if _, body = get(t, browser, address+"/"); strings.Contains(body, "Bring back") {
		t.Error("the button is still there")
	}
}

func TestNewestFirst(t *testing.T) {
	address, browser, _ := start(t, nil)
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	status, body := get(t, browser, address+"/?q=x&by=newest")
	want(t, "newest", status, body, 200, `<option value="newest" selected>`)
	status, body = get(t, browser, address+"/?q=x&by=moon")
	want(t, "moon", status, body, 400, "choose")
}
