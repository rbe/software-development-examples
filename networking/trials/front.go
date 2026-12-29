// front speaks TLS on port 8443 and hands every request on to aimeed.
package main

import (
	"log"
	"net/http"
	"net/http/httputil"
	"net/url"
)

func main() {
	aimeed, err := url.Parse("http://127.0.0.1:8080")
	if err != nil {
		log.Fatal(err)
	}
	proxy := httputil.NewSingleHostReverseProxy(aimeed)
	log.Fatal(http.ListenAndServeTLS("127.0.0.1:8443", "server.pem", "server.key", proxy))
}
