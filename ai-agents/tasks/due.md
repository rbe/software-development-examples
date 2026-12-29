# Task: which reminders are due

Write the file `remind/due.go`, package `remind`, with two functions. The type `Reminder` is in `remind/remind.go`.

    func Due(all []Reminder, today time.Time, days int) []Reminder

1. It returns the reminders whose `Day` is from today to `days` days later, both included.
2. They are sorted by `Day`, and on the same day by `Note`.
3. `today` may have a time of day. Only its date counts.
4. The slice `all` stays as it is, in its order too.

    func Line(r Reminder, today time.Time) string

5. It returns the day, how far away it is, the title and the note, like these three lines:

       2026-06-12, today: Birthday (2026-05-30-birthday.txt)
       2026-06-12, tomorrow: Birthday (2026-05-30-birthday.txt)
       2026-06-12, in 11 days: Birthday (2026-05-30-birthday.txt)

Not wanted: output on the screen, other exported names.
