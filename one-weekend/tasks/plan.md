# Task: from the time of the finished bread to the time of each step

Write `plan.go` with these two functions. Use only the standard library.

    type Step struct { Minutes int; Text string }
    type Event struct { Start time.Time; Text string }

    func ReadSteps(text string) ([]Step, error)
    func Plan(ready time.Time, steps []Step) []Event

## Rules for ReadSteps

1. Each line is a step: a whole number of minutes, a space, and what to do. Empty lines are skipped.
2. The minutes say how long it takes until the next step, or until the bread is ready.
3. An error names the number of the line. Refused are: no number, fewer than 1 or more than 2880 minutes, no text,
   a text of more than 60 bytes, and a file without any step.

## Rules for Plan

4. The last step ends at `ready`. Every other step ends when the next one begins.
5. Minutes are real minutes, also in the night in which the clocks change.
6. The starts are given in the time zone of `ready`, in the order of the steps.

## Example

Ready on Sunday, 7 March 2027, at 8:00 in Berlin, with steps of 300, 45 and 60 minutes:
the starts are 1:15, 6:15 and 7:00.
