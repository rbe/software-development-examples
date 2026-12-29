package web

import (
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"strings"
	"testing"

	"example.org/aimee/feature"
)

func TestLatestOnlyForWhomItIsOn(t *testing.T) {
	_, _, notes := start(t, nil)
	if err := notes.SetUser("ben", ben); err != nil {
		t.Fatal(err)
	}
	aimee := inside(notes)
	for _, title := range []string{"2026-05-01 One", "2026-05-02 Two"} { // fewer than five
		if _, err := aimee.Add(noor, title, "Text."); err != nil {
			t.Fatal(err)
		}
	}
	for _, c := range []struct {
		setting, name, password string
		title, note             bool
	}{
		{"", "noor", secret, false, false},
		{"latest=noor", "noor", secret, true, true},
		{"latest=noor", "ben", ben, false, false},
		{"latest=all", "ben", ben, false, false}, // no notes, and none of somebody else
	} {
		server := httptest.NewUnstartedServer(nil)
		address := "http://" + server.Listener.Addr().String()
		var err error
		if server.Config.Handler, err = New(aimee, notes, address, nil, feature.Parse(c.setting)); err != nil {
			t.Fatal(err)
		}
		server.Start()
		jar, _ := cookiejar.New(nil)
		browser := &http.Client{Jar: jar}
		post(t, browser, address+"/login", "name", c.name, "password", c.password)
		status, page := get(t, browser, address+"/")
		if status != 200 || strings.Contains(page, "Latest notes") != c.title || strings.Contains(page, "Two</a>") != c.note {
			t.Errorf("%q for %s: %d\n%s", c.setting, c.name, status, page)
		}
		server.Close()
	}
}
