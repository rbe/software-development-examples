// Package export is for the exercise and FAULTY ON PURPOSE. It does not belong to Aimee.
package export

import (
	"fmt"
	"net/http"
	"strconv"

	"example.org/aimee/core"
)

// Export sends all notes of a user that match a query, as one text: /export?owner=1&q=terrace
func Export(aimee *core.Aimee) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		number, err := strconv.ParseInt(r.FormValue("owner"), 10, 64)
		if err != nil || number < 1 {
			http.Error(w, "The owner must be a number from 1.", http.StatusBadRequest)
			return
		}
		owner := core.Owner(number)
		hits, err := aimee.Search(owner, "newest", r.FormValue("q"))
		if err != nil {
			http.Error(w, "This query does not work.", http.StatusBadRequest)
			return
		}
		w.Header().Set("Cache-Control", "no-store")
		for _, hit := range hits {
			if note, err := aimee.Get(owner, hit.Source); err == nil {
				fmt.Fprintf(w, "%s\n\n%s\n\n", note.Title, note.Text)
			}
		}
	}
}
