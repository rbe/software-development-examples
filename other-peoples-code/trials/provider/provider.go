// Package provider is a small identity provider for practice. It speaks OpenID Connect like the
// big ones, but it asks for no password: whoever presses a button is that person. Never use it for real.
package provider

import (
	"crypto"
	"crypto/rand"
	"crypto/rsa"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"html/template"
	"math/big"
	"net/http"
	"net/url"
	"sync"
	"time"
)

// Provider knows one client: an application that lets it do the login.
type Provider struct {
	Issuer, ID, Secret, Back string                      // Back is the only address to which it sends people back
	Change                   func(claims map[string]any) // may look at an ID token before it is signed, or spoil it

	key   *rsa.PrivateKey
	lock  sync.Mutex
	codes map[string]order
}

// order is what a code stands for.
type order struct {
	who, nonce, challenge string
	until                 time.Time
}

// New makes a provider with a fresh key.
func New(issuer, id, secret, back string) (*Provider, error) {
	key, err := rsa.GenerateKey(rand.Reader, 2048)
	return &Provider{Issuer: issuer, ID: id, Secret: secret, Back: back, key: key, codes: map[string]order{}}, err
}

// Handler answers at four addresses.
func (p *Provider) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /.well-known/openid-configuration", p.describe)
	mux.HandleFunc("GET /keys", p.keys)
	mux.HandleFunc("/authorize", p.authorize)
	mux.HandleFunc("POST /token", p.token)
	return mux
}

func (p *Provider) describe(w http.ResponseWriter, r *http.Request) {
	send(w, map[string]any{
		"issuer":                                p.Issuer,
		"authorization_endpoint":                p.Issuer + "/authorize",
		"token_endpoint":                        p.Issuer + "/token",
		"jwks_uri":                              p.Issuer + "/keys",
		"response_types_supported":              []string{"code"},
		"subject_types_supported":               []string{"public"},
		"id_token_signing_alg_values_supported": []string{"RS256"},
		"code_challenge_methods_supported":      []string{"S256"},
	})
}

func (p *Provider) keys(w http.ResponseWriter, r *http.Request) {
	public := p.key.PublicKey
	send(w, map[string]any{"keys": []any{map[string]string{
		"kty": "RSA", "use": "sig", "alg": "RS256", "kid": "practice",
		"n": encode(public.N.Bytes()), "e": encode(big.NewInt(int64(public.E)).Bytes()),
	}}})
}

var people = template.Must(template.New("").Parse(`<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Practice provider</title></head>
<body><main>
<h1>Practice provider</h1>
<p>{{.}} wants to know who you are.</p>
<form method="post">
<button name="who" value="248289">I am Noor</button>
<button name="who" value="771203">I am somebody else</button>
</form>
</main></body>
</html>
`))

// authorize talks to the person in the browser and sends them back with a code.
func (p *Provider) authorize(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	if q.Get("client_id") != p.ID || q.Get("redirect_uri") != p.Back {
		http.Error(w, "unknown client or address", http.StatusBadRequest) // and no way back
		return
	}
	if q.Get("response_type") != "code" || q.Get("code_challenge_method") != "S256" {
		http.Error(w, "this provider wants a code with PKCE", http.StatusBadRequest)
		return
	}
	if r.Method != http.MethodPost {
		people.Execute(w, p.ID)
		return
	}
	code := rand.Text()
	p.lock.Lock()
	p.codes[code] = order{r.PostFormValue("who"), q.Get("nonce"), q.Get("code_challenge"), time.Now().Add(time.Minute)}
	p.lock.Unlock()
	back := url.Values{"code": {code}, "state": {q.Get("state")}}
	http.Redirect(w, r, p.Back+"?"+back.Encode(), http.StatusSeeOther)
}

// token talks to the application and exchanges a code for an ID token, once.
func (p *Provider) token(w http.ResponseWriter, r *http.Request) {
	id, secret, _ := r.BasicAuth()
	code := r.PostFormValue("code")
	p.lock.Lock()
	o, known := p.codes[code]
	delete(p.codes, code)
	p.lock.Unlock()
	hash := sha256.Sum256([]byte(r.PostFormValue("code_verifier")))
	switch {
	case id != p.ID || secret != p.Secret:
		refuse(w, http.StatusUnauthorized, "invalid_client")
	case !known || time.Now().After(o.until) || r.PostFormValue("redirect_uri") != p.Back || encode(hash[:]) != o.challenge:
		refuse(w, http.StatusBadRequest, "invalid_grant")
	default:
		send(w, map[string]any{
			"access_token": rand.Text(), "token_type": "Bearer", "expires_in": 300,
			"id_token": p.sign(map[string]any{
				"iss": p.Issuer, "sub": o.who, "aud": p.ID, "nonce": o.nonce,
				"iat": time.Now().Unix(), "exp": time.Now().Add(5 * time.Minute).Unix(),
			}),
		})
	}
}

// sign makes a JSON Web Token: header, claims and signature, with dots between them.
func (p *Provider) sign(claims map[string]any) string {
	if p.Change != nil {
		p.Change(claims)
	}
	header, _ := json.Marshal(map[string]string{"alg": "RS256", "kid": "practice", "typ": "JWT"})
	body, _ := json.Marshal(claims)
	text := encode(header) + "." + encode(body)
	hash := sha256.Sum256([]byte(text))
	signature, err := rsa.SignPKCS1v15(nil, p.key, crypto.SHA256, hash[:])
	if err != nil {
		panic(err)
	}
	return text + "." + encode(signature)
}

func encode(data []byte) string { return base64.RawURLEncoding.EncodeToString(data) }

func refuse(w http.ResponseWriter, status int, reason string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	fmt.Fprintf(w, "{\"error\":%q}\n", reason)
}

func send(w http.ResponseWriter, answer any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	json.NewEncoder(w).Encode(answer)
}
