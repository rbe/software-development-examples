package web

import (
	"strings"
	"testing"
	"testing/synctest"
	"time"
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

func TestADeletedNoteIsForgottenAfterAnHour(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		h := newHistory()
		h.add(1, command{label: "old"})
		time.Sleep(undoLasts / 2)
		h.add(1, command{label: "new"})
		time.Sleep(undoLasts/2 + time.Second)
		if got := h.label(1); got != "new" {
			t.Errorf("the clock of the older one took the newer one away: %q", got)
		}
		time.Sleep(undoLasts)
		if got := h.label(1); got != "" {
			t.Errorf("still in memory: %q", got)
		}
	})
}
