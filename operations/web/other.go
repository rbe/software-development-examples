package web

import (
	"context"
	"crypto/rand"
	"errors"
	"io/fs"
	"log/slog"
	"net/http"
	"net/url"
	"strings"
	"time"

	"github.com/coreos/go-oidc/v3/oidc"
	"golang.org/x/oauth2"

	"example.org/aimee/login"
)

// Other is another service that says who somebody is, by OpenID Connect.
type Other struct {
	origin   string // such as https://login.example
	name     string
	client   *http.Client
	config   oauth2.Config
	verifier *oidc.IDTokenVerifier
}

// NewOther asks the service, called the issuer, for its addresses and keys. Aimee is known there
// under an id and a secret. The address is that of Aimee, as the browser sees it.
func NewOther(issuer, id, secret, address string) (*Other, error) {
	where, err := url.Parse(issuer)
	if err != nil {
		return nil, err
	}
	client := &http.Client{Timeout: 5 * time.Second}
	provider, err := oidc.NewProvider(oidc.ClientContext(context.Background(), client), issuer)
	if err != nil {
		return nil, err
	}
	return &Other{
		origin: where.Scheme + "://" + where.Host,
		name:   where.Host,
		client: client,
		config: oauth2.Config{
			ClientID:     id,
			ClientSecret: secret,
			Endpoint:     provider.Endpoint(),
			RedirectURL:  address + "/login/back",
			Scopes:       []string{oidc.ScopeOpenID}, // who it is, and nothing else
		},
		verifier: provider.Verifier(&oidc.Config{ClientID: id}),
	}, nil
}

// label is the name for the button. Without another service, there is no button.
func (o *Other) label() string {
	if o == nil {
		return ""
	}
	return o.name
}

// leave sends the browser to the other service, with three secrets for the way back.
func (s *server) leave(w http.ResponseWriter, r *http.Request) {
	state, nonce, verifier := rand.Text(), rand.Text(), oauth2.GenerateVerifier()
	http.SetCookie(w, s.cookie("trip", state+"."+nonce+"."+verifier, 10*time.Minute))
	address := s.other.config.AuthCodeURL(state, oidc.Nonce(nonce), oauth2.S256ChallengeOption(verifier))
	http.Redirect(w, r, address, http.StatusSeeOther)
}

// comeBack receives the browser again. What stands in the address is only a claim.
func (s *server) comeBack(w http.ResponseWriter, r *http.Request) {
	http.SetCookie(w, s.cookie("trip", "", -time.Second)) // each trip counts once
	trip := strings.Split(s.token(r, "trip"), ".")
	if len(trip) != 3 || r.FormValue("state") != trip[0] {
		s.showLogin(w, r, http.StatusBadRequest, "This login did not begin in this browser. Please start again.")
		return
	}
	proof, err := s.other.redeem(r.Context(), r.FormValue("code"), trip[1], trip[2])
	if err != nil {
		slog.WarnContext(r.Context(), "login refused", "error", err)
		s.showLogin(w, r, http.StatusUnauthorized, "The login through "+s.other.name+" did not work.")
		return
	}
	s.recognize(w, r, proof)
}

// redeem exchanges the code for an ID token, straight from server to server, and checks the token.
func (o *Other) redeem(ctx context.Context, code, nonce, verifier string) (*oidc.IDToken, error) {
	ctx = oidc.ClientContext(ctx, o.client)
	answer, err := o.config.Exchange(ctx, code, oauth2.VerifierOption(verifier))
	if err != nil {
		return nil, err
	}
	raw, ok := answer.Extra("id_token").(string)
	if !ok {
		return nil, errors.New("the answer has no ID token")
	}
	proof, err := o.verifier.Verify(ctx, raw) // signature, issuer, audience, expiry
	if err != nil {
		return nil, err
	}
	if proof.Nonce != nonce {
		return nil, errors.New("the ID token belongs to another login")
	}
	return proof, nil
}

// recognize decides what the proof is good for. The other service says who somebody is.
// Whether this person may enter is for Aimee to decide.
func (s *server) recognize(w http.ResponseWriter, r *http.Request, proof *oidc.IDToken) {
	user, err := s.users.UserByToken(login.Session, s.token(r, login.Session))
	if err == nil { // logged in already: connect the two accounts
		err = s.users.Connect(user, proof.Issuer, proof.Subject)
	} else if errors.Is(err, fs.ErrNotExist) {
		user, err = s.users.UserByIdentity(proof.Issuer, proof.Subject)
	}
	switch {
	case errors.Is(err, fs.ErrNotExist):
		s.showLogin(w, r, http.StatusForbidden, "Aimee does not know this account. Log in with your password and connect it first.")
	case errors.Is(err, fs.ErrExist):
		s.showLogin(w, r, http.StatusForbidden, "This account is connected with somebody else.")
	case err != nil:
		failed(w, r, err)
	default:
		s.enter(w, r, user)
	}
}
