// certificate checks certificates like a browser, with two authorities made for practice.
package main

import (
	"crypto/ed25519"
	"crypto/x509"
	"crypto/x509/pkix"
	"fmt"
	"log"
	"math/big"
	"time"
)

var day = time.Date(2026, time.December, 29, 0, 0, 0, 0, time.UTC)

// authority signs certificates. Its private key would lie in a safe.
type authority struct {
	certificate *x509.Certificate
	private     ed25519.PrivateKey
}

func newAuthority(name string) authority {
	public, private, _ := ed25519.GenerateKey(nil) // never fails
	content := &x509.Certificate{SerialNumber: big.NewInt(1), Subject: pkix.Name{CommonName: name},
		NotBefore: day.AddDate(-1, 0, 0), NotAfter: day.AddDate(9, 0, 0), IsCA: true, BasicConstraintsValid: true}
	return authority{sign(content, content, public, private), private}
}

// issue says: this public key belongs to this name, for 90 days.
func (a authority) issue(name string, public ed25519.PublicKey) *x509.Certificate {
	content := &x509.Certificate{SerialNumber: big.NewInt(2), DNSNames: []string{name},
		NotBefore: day, NotAfter: day.AddDate(0, 0, 90)}
	return sign(content, a.certificate, public, a.private)
}

func sign(content, by *x509.Certificate, public ed25519.PublicKey, private ed25519.PrivateKey) *x509.Certificate {
	data, err := x509.CreateCertificate(nil, content, by, public, private)
	if err != nil {
		log.Fatal(err)
	}
	certificate, err := x509.ParseCertificate(data)
	if err != nil {
		log.Fatal(err)
	}
	return certificate
}

func main() {
	known, stranger := newAuthority("Practice authority"), newAuthority("Stranger")
	public, _, _ := ed25519.GenerateKey(nil) // the server keeps the private key
	trusted := x509.NewCertPool()
	trusted.AddCert(known.certificate)

	for _, visit := range []struct {
		name        string // in the address bar
		certificate *x509.Certificate
		days        int // from now
	}{
		{"aimee.example", known.issue("aimee.example", public), 1},
		{"aimee.example", known.issue("print-shop.example", public), 1},
		{"aimee.example", known.issue("aimee.example", public), 91},
		{"aimee.example", stranger.issue("aimee.example", public), 1},
		{"aimee-login.example", known.issue("aimee-login.example", public), 1},
	} {
		_, err := visit.certificate.Verify(x509.VerifyOptions{
			DNSName: visit.name, Roots: trusted, CurrentTime: day.AddDate(0, 0, visit.days)})
		fmt.Printf("%s, day %d: ", visit.name, visit.days)
		if err != nil {
			fmt.Println(err)
			continue
		}
		fmt.Println("valid")
	}
}
