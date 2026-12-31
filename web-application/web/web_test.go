package web

import (
	"net/http"
	"net/url"
	"strings"
	"testing"
)

func TestSearch(t *testing.T) {
	address, notes := start(t)
	if _, err := notes.Add("Ladder", "In the shed."); err != nil {
		t.Fatal(err)
	}
	for _, c := range []struct {
		path, text string
		status     int
	}{
		{"/", "Search your notes", 200},
		{"/?q=ladder", "Notes found: 1", 200},
		{"/?q=ladder+and+and", "character 12", 400},
		{"/ladder", "404 page not found", 404},
		{"/static/search.js", "addEventListener", 200},
		{"/search?q=ladder", `"title":"Ladder"`, 200},
	} {
		answer, err := http.Get(address + c.path)
		want(t, c.path, answer, err, c.status, c.text)
	}
}

func TestNewNote(t *testing.T) {
	address, _ := start(t)
	send := func(title string) (*http.Response, error) {
		return http.PostForm(address+"/new", url.Values{"title": {title}, "text": {"<script>alert(1)</script>"}})
	}
	answer, err := send("  Bins   on Tuesday ")
	want(t, "saved, and led to the note", answer, err, 200, "<h1>Bins on Tuesday</h1>")
	answer, err = send("Bins")
	want(t, "foreign code is only text", answer, err, 200, "&lt;script&gt;alert(1)&lt;/script&gt;")
	answer, err = send(" ")
	want(t, "no title, the text stays", answer, err, 400, "&lt;script&gt;")
	answer, err = send(strings.Repeat("x", 201))
	want(t, "a long title", answer, err, 400, "up to 200 characters")
}

func TestGuards(t *testing.T) {
	address, _ := start(t)
	for _, c := range []struct {
		host, site string
		status     int
	}{{"", "same-origin", 200}, {"", "cross-site", 403}, {"", "same-site", 403}, {"evil.example", "same-origin", 421}} {
		request, err := http.NewRequest("POST", address+"/new", strings.NewReader("title=Pay"))
		if err != nil {
			t.Fatal(err)
		}
		request.Header.Set("Content-Type", "application/x-www-form-urlencoded")
		request.Header.Set("Sec-Fetch-Site", c.site)
		if c.host != "" {
			request.Host = c.host
		}
		answer, err := http.DefaultClient.Do(request)
		want(t, c.host+" "+c.site, answer, err, c.status, "")
	}
}
