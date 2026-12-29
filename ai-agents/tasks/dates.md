# Task: find the dates in a note

Write the file `remind/dates.go`, package `remind`, with

    func Dates(text string, written time.Time) []time.Time

It returns the days that a text names. `written` is the day of the note.

1. Two forms count: `2026-07-20`, and a day with an English month, `12 June` or `12 June 2026`.
2. Without a year, it is the first such day that is not before `written`.
3. A day that does not exist, such as `30 February`, is left out.
4. Month and day alone (`October 2026`, `Thursday`) are not enough. They are left out.
5. The days are midnight in UTC, sorted, and each one occurs once.
6. A longer number is not a date: `12026-07-201` and `112 June` are left out.

Example: written on 2026-05-30, "Emil turns seven on 12 June." gives 2026-06-12.
Written on 2026-07-01, it gives 2027-06-12.

Not wanted: other languages, times of day, other exported names.

## Way

Added after a first attempt in which the package `time` was used with methods that it does not have.

- One regular expression for each form, with `\b` at both ends. Write the twelve months into the second one.
- `time.Parse(time.DateOnly, "2026-07-20")` and `time.Parse("2 January 2006", "12 June 2026")` return an error for a day that does not exist. Use nothing else to check a day.
- Sort with `slices.SortFunc(days, time.Time.Compare)` and remove doubles with `slices.Compact`.
