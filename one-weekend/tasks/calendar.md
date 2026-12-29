# Task: the plan as a file for a calendar

Write `calendar.go` with this function. Use only the standard library.

    func Calendar(events []Event, now time.Time) string

## Rules

1. The result is a calendar as in RFC 5545, with one event for each step, in the same order.
2. The start is in UTC, like `DTSTART:20270307T070000Z`. The device of the reader turns it into local time.
3. Each event has an alarm that is shown at the moment of the start.
4. In texts, backslash, comma and semicolon get a backslash in front. Texts have no line breaks.
5. Every line ends with \r\n.
6. `now` is the time stamp of all events. The function does not look at the clock itself.
7. Two different events never have the same UID. The same plan, made twice, has the same UIDs.
