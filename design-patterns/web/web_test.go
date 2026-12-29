package web

import (
	"io"
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"net/url"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"example.org/aimee/search"
	memstore "example.org/aimee/store/memory"
	"example.org/aimee/store/sqlite"
	"example.org/aimee/trials/provider"
)

const secret = "correct horse battery staple"

func ways(source search.Source) search.Ways {
	return search.Ways{"best": search.Best(source), "newest": search.Newest(source)}
}

// start runs Aimee with one user, noor, and gives back a browser without pictures.
func start(t *testing.T, change func(claims map[string]any)) (address string, browser *http.Client, notes *sqlite.Store) {
	notes, err := sqlite.Open(filepath.Join(t.TempDir(), "test.db"), time.Now)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { notes.Close() })
	if err := notes.SetUser("noor", Hash(secret)); err != nil {
		t.Fatal(err)
	}

	aimee := httptest.NewUnstartedServer(nil)
	address = "http://" + aimee.Listener.Addr().String()
	service := httptest.NewUnstartedServer(nil)
	issuer := "http://" + service.Listener.Addr().String()
	practice, err := provider.New(issuer, "aimee", "practice-secret", address+"/login/back")
	if err != nil {
		t.Fatal(err)
	}
	practice.Change = change
	service.Config.Handler = practice.Handler()
	service.Start()
	t.Cleanup(service.Close)
	other, err := NewOther(issuer, "aimee", "practice-secret", address)
	if err != nil {
		t.Fatal(err)
	}
	aimee.Config.Handler, err = New(ways(notes), notes, notes, address, other)
	if err != nil {
		t.Fatal(err)
	}
	aimee.Start()
	t.Cleanup(aimee.Close)

	jar, _ := cookiejar.New(nil)
	return address, &http.Client{Jar: jar}, notes
}

func get(t *testing.T, browser *http.Client, address string) (int, string) {
	t.Helper()
	answer, err := browser.Get(address)
	return read(t, answer, err)
}

func post(t *testing.T, browser *http.Client, address string, fields ...string) (int, string) {
	t.Helper()
	form := url.Values{}
	for i := 0; i < len(fields); i += 2 {
		form.Set(fields[i], fields[i+1])
	}
	answer, err := browser.PostForm(address, form)
	return read(t, answer, err)
}

func read(t *testing.T, answer *http.Response, err error) (int, string) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
	defer answer.Body.Close()
	body, err := io.ReadAll(answer.Body)
	if err != nil {
		t.Fatal(err)
	}
	return answer.StatusCode, string(body)
}

func want(t *testing.T, what string, status int, body string, wantStatus int, wantBody string) {
	t.Helper()
	if status != wantStatus || !strings.Contains(body, wantBody) {
		t.Errorf("%s: got %d %.300s, want %d with %q", what, status, body, wantStatus, wantBody)
	}
}

func TestNothingWithoutLogin(t *testing.T) {
	address, browser, notes := start(t, nil)
	name, err := notes.Add("Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	for _, path := range []string{"/", "/?q=ladder", "/note/" + name, "/new"} {
		status, body := get(t, browser, address+path)
		want(t, path, status, body, 200, "Log in to Aimee")
		if strings.Contains(body, "shed") {
			t.Errorf("%s shows a note", path)
		}
	}
	for _, path := range []string{"/search?q=ladder", "/notes/" + name} {
		status, body := get(t, browser, address+path)
		want(t, path, status, body, 401, `{"error":"log in first"}`)
	}

	status, body := post(t, browser, address+"/login", "name", "noor", "password", secret)
	want(t, "login", status, body, 200, "Log out noor")
	status, body = get(t, browser, address+"/?q=ladder")
	want(t, "search", status, body, 200, "In the shed.")
	status, body = get(t, browser, address+"/search?q=ladder")
	want(t, "interface", status, body, 200, `"title":"Ladder"`)
	status, body = get(t, browser, address+"/?q=ladder+and+and")
	want(t, "mistake", status, body, 400, "character 12")

	own, _ := url.Parse(address)
	old := browser.Jar.Cookies(own)
	status, body = post(t, browser, address+"/logout")
	want(t, "logout", status, body, 200, "Log in to Aimee")
	browser.Jar.SetCookies(own, old) // somebody has kept a copy
	status, body = get(t, browser, address+"/search?q=ladder")
	want(t, "old cookie", status, body, 401, "log in first")
}

func TestForeignCodeIsOnlyText(t *testing.T) {
	address, browser, _ := start(t, nil)
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	status, body := post(t, browser, address+"/new", "title", "<b>Hi</b>", "text", "<script>alert(1)</script>")
	want(t, "note", status, body, 200, "&lt;script&gt;alert(1)&lt;/script&gt;")
	if strings.Contains(body, "<b>") {
		t.Error("the title became HTML")
	}
	status, body = post(t, browser, address+"/new", "title", " ", "text", "Lost?")
	want(t, "no title", status, body, 400, "Not saved: a note needs a title of up to 200 characters")
	want(t, "the text stays in the form", status, body, 400, "Lost?")
}

func TestGuards(t *testing.T) {
	address, browser, _ := start(t, nil)
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	ask := func(host, site string) int {
		request, _ := http.NewRequest("POST", address+"/new", strings.NewReader("title=Pay"))
		request.Header.Set("Content-Type", "application/x-www-form-urlencoded")
		request.Header.Set("Sec-Fetch-Site", site)
		if host != "" {
			request.Host = host
		}
		answer, err := browser.Do(request)
		if err != nil {
			t.Fatal(err)
		}
		answer.Body.Close()
		return answer.StatusCode
	}
	for _, c := range []struct {
		host, site string
		status     int
	}{{"", "same-origin", 200}, {"", "cross-site", 403}, {"", "same-site", 403}, {"evil.example", "same-origin", 421}} {
		if got := ask(c.host, c.site); got != c.status {
			t.Errorf("host %q, from %s: got %d, want %d", c.host, c.site, got, c.status)
		}
	}
}

func TestCookiesOverHTTPS(t *testing.T) {
	_, _, notes := start(t, nil)
	aimee, err := New(ways(notes), notes, notes, "https://aimee.example", nil)
	if err != nil {
		t.Fatal(err)
	}
	form := url.Values{"name": {"noor"}, "password": {secret}}
	request := httptest.NewRequest("POST", "https://aimee.example/login", strings.NewReader(form.Encode()))
	request.Header.Set("Content-Type", "application/x-www-form-urlencoded")
	answer := httptest.NewRecorder()
	aimee.ServeHTTP(answer, request)
	cookies := answer.Result().Cookies()
	if len(cookies) != 2 || cookies[0].Name != "__Host-session" || !cookies[0].Secure || !cookies[0].HttpOnly {
		t.Errorf("cookies: %v", cookies)
	}
}

func TestPasswords(t *testing.T) {
	one, two := Hash(secret), Hash(secret)
	if one == two {
		t.Error("no salt")
	}
	if !Check(secret, one) || !Check(secret, two) || Check(secret+" ", one) || Check("", "") {
		t.Error("Check is wrong")
	}
}

func TestLimiter(t *testing.T) {
	l := newLimiter()
	clock := time.Now()
	l.now = func() time.Time { return clock }
	for i := range free {
		if wait := l.take("strangers"); wait != 0 {
			t.Fatalf("attempt %d waits %v", i+1, wait)
		}
	}
	for _, want := range []time.Duration{4, 8, 16, 32, 60, 60} {
		if wait := l.take("strangers"); wait != want*time.Second {
			t.Errorf("wait %v, want %v s", wait, int(want))
		}
		clock = clock.Add(want * time.Second)
		l.take("strangers")
	}
	if l.take("known device") != 0 {
		t.Error("the owner is locked out too")
	}
	clock = clock.Add(forget + time.Second)
	if l.take("strangers") != 0 {
		t.Error("nothing is forgotten")
	}
}

func TestOwnerIsNotLockedOut(t *testing.T) {
	address, owner, _ := start(t, nil)
	post(t, owner, address+"/login", "name", "noor", "password", secret)
	post(t, owner, address+"/logout")

	stranger := &http.Client{}
	for range free {
		status, body := post(t, stranger, address+"/login", "name", "noor", "password", "tulip")
		want(t, "guess", status, body, 401, "The name or the password is wrong.")
	}
	status, body := post(t, stranger, address+"/login", "name", "noor", "password", secret)
	want(t, "even the right one waits", status, body, 429, "Too many wrong attempts.")
	status, body = post(t, owner, address+"/login", "name", "noor", "password", secret)
	want(t, "the owner", status, body, 200, "Log out noor")
}

// through logs in at the provider for practice, as the person with this number.
func through(t *testing.T, browser *http.Client, address, who string) (int, string) {
	t.Helper()
	answer, err := browser.PostForm(address+"/login/other", nil)
	if err != nil {
		t.Fatal(err)
	}
	answer.Body.Close()
	return post(t, browser, answer.Request.URL.String(), "who", who)
}

func TestLoginThroughAnotherService(t *testing.T) {
	address, browser, _ := start(t, nil)
	status, body := through(t, browser, address, "248289")
	want(t, "not connected yet", status, body, 403, "does not know this account")

	post(t, browser, address+"/login", "name", "noor", "password", secret)
	status, body = through(t, browser, address, "248289")
	want(t, "connect", status, body, 200, "Log out noor")
	post(t, browser, address+"/logout")
	status, body = through(t, browser, address, "248289")
	want(t, "log in", status, body, 200, "Log out noor")
	post(t, browser, address+"/logout")
	status, body = through(t, browser, address, "771203")
	want(t, "somebody else", status, body, 403, "does not know this account")
	status, body = get(t, browser, address+"/login/back?code=x&state=y")
	want(t, "a link from a stranger", status, body, 400, "did not begin in this browser")
}

func TestSpoiledProofs(t *testing.T) {
	for name, change := range map[string]func(claims map[string]any){
		"for another application": func(c map[string]any) { c["aud"] = "photo-printer" },
		"from another service":    func(c map[string]any) { c["iss"] = "http://evil.example" },
		"too old":                 func(c map[string]any) { c["exp"] = time.Now().Add(-time.Hour).Unix() },
		"from another login":      func(c map[string]any) { c["nonce"] = "x" },
	} {
		t.Run(name, func(t *testing.T) {
			address, browser, _ := start(t, change)
			status, body := through(t, browser, address, "248289")
			want(t, name, status, body, 401, "did not work")
		})
	}
}

// The pages do not notice where the notes are. The users stay in the database.
func TestNotesInMemory(t *testing.T) {
	_, _, users := start(t, nil)
	notes := memstore.New(time.Now)
	name, err := notes.Add("Ladder", "In the shed.")
	if err != nil {
		t.Fatal(err)
	}
	aimee := httptest.NewUnstartedServer(nil)
	address := "http://" + aimee.Listener.Addr().String()
	if aimee.Config.Handler, err = New(ways(notes), notes, users, address, nil); err != nil {
		t.Fatal(err)
	}
	aimee.Start()
	t.Cleanup(aimee.Close)
	jar, _ := cookiejar.New(nil)
	browser := &http.Client{Jar: jar}
	post(t, browser, address+"/login", "name", "noor", "password", secret)
	status, body := get(t, browser, address+"/?q=ladder")
	want(t, "search", status, body, 200, "/note/"+name)
}
