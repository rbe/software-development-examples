// neighbor serves one page on port 8081. The page asks Aimee, on port 8080, for notes.
package main

import (
	"fmt"
	"log"
	"net/http"
)

const page = `<!doctype html>
<title>The neighbor</title>
<p id="answer">Waiting.</p>
<script>
  const show = (text) => { document.querySelector("#answer").textContent = text; };
  fetch("http://127.0.0.1:8080/search?q=terrace")
    .then((answer) => answer.json())
    .then((found) => show("I can read: " + found.hits.map((hit) => hit.title).join(", ")))
    .catch((error) => show(error.message));
</script>`

func main() {
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		fmt.Fprint(w, page)
	})
	log.Fatal(http.ListenAndServe("127.0.0.1:8081", nil))
}
