package web

import (
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"example.org/aimee/core"
	"example.org/aimee/meaning/standin"
)

// The doors that came with the search by meaning, tried by two users.
func TestMeaningOnThePages(t *testing.T) {
	_, _, notes := start(t, nil)
	if err := notes.SetUser("ben", ben); err != nil {
		t.Fatal(err)
	}
	model := &standin.Model{Name: "one"}
	byMeaning := core.Meaning(model, notes)
	ways := core.Ways{"best": core.Best(notes), "meaning": byMeaning, "both": core.Both(core.AnyWord(notes), byMeaning)}
	aimee := core.New(ways, notes, time.Now).WithVectors(notes)
	garden, _ := aimee.Add(noor, "Beer garden", "Under the chestnut.")
	aimee.Add(noor, "Terrace", "On the roof.")
	aimee.Add(noor+1, "Terrace of ben", "Secret.")
	if number, err := core.Learn(t.Context(), model, notes); number != 3 || err != nil {
		t.Fatal(number, err)
	}

	server := httptest.NewUnstartedServer(nil)
	address := "http://" + server.Listener.Addr().String()
	var err error
	if server.Config.Handler, err = New(aimee, notes, address, nil, nil); err != nil {
		t.Fatal(err)
	}
	server.Start()
	t.Cleanup(server.Close)
	jar, _ := cookiejar.New(nil)
	browser := &http.Client{Jar: jar}
	post(t, browser, address+"/login", "name", "noor", "password", secret)

	status, page := get(t, browser, address+"/?q=sit+outside")
	want(t, "words and meaning is the first choice", status, page, 200, "Notes found: 2")
	status, answer := get(t, browser, address+"/search?q=sit+outside")
	want(t, "programs still get words", status, answer, 200, `"hits":[]`)
	status, answer = get(t, browser, address+"/search?by=meaning&q=sit+outside")
	want(t, "interface", status, answer, 200, "Beer garden")
	status, note := get(t, browser, address+"/note/"+garden)
	want(t, "related", status, note, 200, "Related notes")
	for _, text := range []string{page, answer, note} {
		if strings.Contains(text, "ben") || !strings.Contains(text, "Terrace") {
			t.Errorf("noor sees: %s", text)
		}
	}

	model.Down = true
	for _, path := range []string{"/?q=outside", "/search?by=both&q=outside"} {
		status, body := get(t, browser, address+path)
		want(t, path, status, body, 503, "does not answer at the moment")
	}
	status, answer = get(t, browser, address+"/search?q=chestnut")
	want(t, "words need no model", status, answer, 200, "Beer garden")
}
