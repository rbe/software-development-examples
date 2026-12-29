# 7. The model only drafts

Date: 2026-12-29. Status: accepted.

## Context

Aimee is to answer questions in one sentence. A language model can do that, and it can also make things up, follow a note that gives orders, fail, or send a bill. Which model is best changes every few months.

## Decision

- The core knows a model only as the interface `core.Model`, with two methods. The package `chat` knows the prompts and the form of the service. The model runs on this computer unless somebody sets another address.
- A model gets the question and at most five notes of the person who asks, and nothing about that person.
- It writes a draft with quotes. The core throws away every source that was not given to it or whose quote does not stand in the note. Without a source that holds, the answer is "I don't know".
- For a question with a date, it may write a query. The parser and the owner of the notes limit what that can find.
- The answer is plain text. Links lead only to notes and are made by Aimee.
- Questions are counted per day, and neither stored nor logged. The count has a limit.

## Consequences

- If the model is down or the limit is reached, the notes that fit best still appear.
- A quote that is there does not prove that the sentence above it is right. The reader has to look.
- Each question costs two requests.
- A new model, or a changed prompt, needs a run of `clients/judge.py` first.
