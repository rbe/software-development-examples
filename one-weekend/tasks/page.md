# Task: one page

Write `page.go`, `page.html` and `main.go`. Use only the standard library.

    func NewPage(steps []Step, zone *time.Location, clock func() time.Time) http.Handler

## Rules

1. `GET /` shows a form with one field, day and time, and explains nothing else. The field begins with next Sunday, 8:00.
2. `GET /?ready=2027-03-07T08:00` shows the starts of all steps too, with weekday, date and time, and a link to the calendar file.
3. `GET /bread.ics?ready=2027-03-07T08:00` returns the calendar as `text/calendar`.
4. The time in the address is meant in `zone`, whatever zone the server lives in.
5. A time that cannot be read gives status 400 and a sentence that says what to do.
6. Every other address gives 404.
7. If the first step lies in the past, the page says so above the steps and names the earliest time that is
   possible. A first step that begins right now is not too late.
8. The settings are `BREAD_ZONE` (default `Europe/Berlin`) and `BREAD_LISTEN` (default `127.0.0.1:8085`).
   A zone that does not exist stops the program at the start.
9. The program is one file. It needs no other file on the server.
