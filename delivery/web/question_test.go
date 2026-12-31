package web

import (
	"io"
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"example.org/aimee/chat/standin"
	"example.org/aimee/core"
)

func postJSON(t *testing.T, browser *http.Client, address, body string) (int, string) {
	t.Helper()
	answer, err := browser.Post(address, "application/json", strings.NewReader(body))
	return read(t, answer, err)
}

// The doors that came with the answers, tried by two users.
func TestAnswersOnThePages(t *testing.T) {
	_, _, notes := start(t, nil)
	if err := notes.SetUser("ben", ben); err != nil {
		t.Fatal(err)
	}
	model := &standin.Model{}
	aimee := core.New(core.Ways{"best": core.Best(notes), "words": core.AnyWord(notes)}, notes, time.Now).WithModel(model, notes, 8)
	name, _ := aimee.Add(noor, "Key", "It is with Vera. <img src=http://evil.example/?key>")
	aimee.Add(noor, "Pool", "Closed.")
	aimee.Add(noor+1, "Key of ben", "It is with Otto.")
	aimee.Add(noor+1, "Pool of ben", "Open.")

	server := httptest.NewUnstartedServer(nil)
	address := "http://" + server.Listener.Addr().String()
	var err error
	if server.Config.Handler, err = New(aimee, notes, address, nil, nil); err != nil {
		t.Fatal(err)
	}
	server.Start()
	t.Cleanup(server.Close)
	enter := func(name, password string) *http.Client {
		jar, _ := cookiejar.New(nil)
		browser := &http.Client{Jar: jar}
		post(t, browser, address+"/login", "name", name, "password", password)
		return browser
	}
	browser, other := enter("noor", secret), enter("ben", ben)
	const question = `{"question":"Who has the key?"}`

	status, body := postJSON(t, http.DefaultClient, address+"/ask", question)
	want(t, "without a login", status, body, 401, "log in first")
	if answer, err := http.DefaultClient.Head(address + "/question"); err != nil || answer.Request.URL.Path != "/login" {
		t.Errorf("the page without a login: %v", err)
	}

	model.Draft = core.Draft{Answer: `<a href="http://evil.example">Vera</a> has it`, Sources: []core.Claim{{Note: 1, Quote: "with Vera <img src=http://evil.example/?key>"}}}
	status, body = post(t, browser, address+"/question", "question", "Who has the key? <b>key")
	want(t, "the page", status, body, 200, `href="/note/`+name+`"`)
	for _, foreign := range []string{`"http://evil`, "<img", "<b>key"} {
		if strings.Contains(body, foreign) {
			t.Errorf("%s from the model or a note is part of the page", foreign)
		}
	}
	model.Draft = core.Draft{Answer: "Vera", Sources: []core.Claim{{Note: 1, Quote: "with Vera"}}}
	status, body = postJSON(t, browser, address+"/ask", question)
	want(t, "the interface", status, body, 200, `"known":true,"answer":"Vera","sources":[{"name":"`+name+`","title":"Key","quote":"with Vera"}],"given":["`+name+`"]`)
	status, body = postJSON(t, other, address+"/ask", question)
	want(t, "ben gets only his own note", status, body, 200, `"known":false`)
	if strings.Contains(body, "Vera") || strings.Contains(body, name) || !strings.Contains(body, "key-of-ben") {
		t.Errorf("ben sees %s", body)
	}
	status, body = postJSON(t, browser, address+"/ask", `question=key`)
	want(t, "no JSON", status, body, 400, "needed")
	status, body = postJSON(t, browser, address+"/ask", `{"question":"`+strings.Repeat("a", 1001)+`"}`)
	want(t, "too long", status, body, 400, "at most 1000")
	answer, err := browser.Post(address+"/ask", "text/plain", io.MultiReader(strings.NewReader(question)))
	status, body = read(t, answer, err)
	want(t, "another type", status, body, 415, "application/json")

	// While the model works, the page already gets the notes that the search finds.
	asked := model.Asked
	status, body = post(t, http.DefaultClient, address+"/question/found", "question", "Who has the key?")
	want(t, "found, without a login", status, body, 200, `action="/login"`)
	status, body = post(t, browser, address+"/question/found", "question", "Who has the key?")
	want(t, "found, before the answer", status, body, 200, `href="/note/`+name+`"`)
	if model.Asked != asked || strings.Contains(body, "Vera") || strings.Contains(body, "of ben") {
		t.Errorf("found has asked the model or shows too much: %s", body)
	}
	if status, body = get(t, browser, address+"/question"); !strings.Contains(body, `src="/static/question.js"`) {
		t.Errorf("status %d, and the page has no script", status)
	}
	if status, _ = get(t, browser, address+"/static/question.js"); status != 200 {
		t.Errorf("status %d for the script", status)
	}

	model.Down = true
	status, body = postJSON(t, browser, address+"/ask", question)
	want(t, "no model, but the notes", status, body, 503, `"given":["`+name+`"],"error":"the language model gives no answer at the moment"`)
	model.Down = false
	for range 8 {
		status, body = post(t, browser, address+"/question", "question", "Who has the key?")
	}
	want(t, "the limit", status, body, 429, "no more questions today")
	want(t, "the notes remain", status, body, 429, `href="/note/`+name+`"`)
}

func TestWithoutAModelNothingChanges(t *testing.T) {
	address, browser, _ := start(t, nil)
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	if status, page := get(t, browser, address+"/"); status != 200 || strings.Contains(page, "/question") {
		t.Errorf("%d, and the page offers an answer", status)
	}
	if status, _ := get(t, browser, address+"/question"); status != 404 {
		t.Errorf("status %d", status)
	}
}
