# What Aimee withstands, and what not

Last looked at: 2026-12-29. Look again whenever a new door opens.

## What we protect

The notes of each person, against everybody else. The passwords and keys. That nobody changes or deletes a note without the right to do so.

## What can go wrong, and the test for it

| Somebody | wants to | What stands in the way | Test |
|---|---|---|---|
| without a login | read or change notes | `members` in front of every page and the interface | `TestNothingWithoutLogin` |
| with a login | open, delete or bring back somebody else's note by its name | every question carries the owner; no such note means "no note" | `TestNobodyReachesSomebodyElsesNote` |
| with a login | learn from scores, numbers or names what others have | counts and names are per owner | `TestContract`, part "others change nothing" |
| with a login | find somebody else's note by its meaning, or among the related ones | the vectors are chosen by owner before anything is compared | `TestNobodyFindsSomebodyElsesNoteByMeaning`, `TestMeaningOnThePages` |
| who gets the files of the database | read what was deleted long ago | deleted text, words and vectors are overwritten | `TestNothingIsLeftInTheFiles`, `TestADeletedNoteDoesNotComeBack` |
| who answers in place of the service for vectors | send the notes on to another address | `aimeed` follows no redirection | `TestNotesGoNowhereElse` |
| with a login | get an answer from somebody else's notes | the notes for the model are chosen by owner | `TestNobodyGetsAnswersFromSomebodyElsesNotes`, `TestAnswersOnThePages` |
| who writes a note, for example one that was imported | make the model answer something else (prompt injection) | the model has no tools; without a quote from a note there is no answer; its text never becomes a link or a picture | `TestOnlyProvenAnswers`, `TestAnswersOnThePages` |
| who answers in place of the language model | send questions and notes on to another address, or read the key on the way | no redirection, no key without TLS | `TestQuestionsGoNowhereElse`, `TestTheKeyNeedsEncryption` |
| with a login | run up a bill | a limit for each day | `TestTheLimitHolds`, `TestQuestionsAreOnlyCounted` |
| without a login | guess a password | waiting after five attempts, a list of known passwords | `TestLimiter`, `TestKnownPasswords` |
| with their own website | send requests from a visitor's browser | checks of origin and host | `TestGuards` |
| who writes a note | run code in a reader's browser | templates, Content Security Policy | `TestForeignCodeIsOnlyText` |
| who writes a query | change the SQL | placeholders only | `TestAnInjectionIsOnlyAStrangeWord` |
| with a false proof from another service | log in as somebody else | signature, audience, expiry, nonce | `TestSpoiledProofs` |
| who can put files into the folder | read what only `aimeed` may read, through a link | links do not lead out of the folder | `TestALinkDoesNotLeadOutOfTheFolder` |
| who sends a prepared PDF | reach the disk or fill the memory | a fence around the library | `TestFence` |
| on the way between browser and server | read or change what passes | TLS in front of `aimeed`, cookies only over TLS | `test.py`, "it answers over TLS" and "without TLS, a visitor is sent on" |
| on the Internet | reach `aimeed` around the program in front | no port of `aimeed` is open on the server | `test.py`, "only the front can be reached" |
| on the Internet | log in on the server | keys only, no passwords; `aimee` is no administrator | `test.py`, "no password opens the server", "aimee is no administrator" |
| on the network | send or fetch changes as another device | a key, and TLS outside of this computer | `TestOverHTTP`, `TestTheKeyIsNotSentInTheOpen` |
| on the Internet, without a login | learn something from `/health` | it says only whether Aimee is well, and which commit runs | `TestHealth` |
| who has got the key of the pipeline | read files on the server or run commands there | the key starts `receive.sh` and nothing else | `test.py`, "the key of the pipeline can only deliver" |
| on the Internet | read the numbers of `aimeed` | they are on a port that only the container itself can reach | `test.py`, "the numbers are not open" |
| who reads the log or the numbers | learn what stands in a note, a name or a question | the pattern of an address in place of the address | `TestNeitherLogNorNumbersNameANote`, `TestQuestionsAreCountedByResult` |
| who has got the key of the nightly job | change or delete notes on the server | the key starts four words of `care.sh`, and none of them writes to the database. It can read all notes | `test.py`, "the key of the night cannot restore" |
| who restores a copy | bring back what was deleted | `aimeed forget` | `TestADeletedNoteDoesNotComeBackWithACopy`, `TestEveryWayOfDeletingIsRemembered` |
| with another account on the computer | copy the database | rights on the file | `TestOnlyTheOwnAccountReadsTheDatabase` |
| who writes a note, for example one that was imported | use an assistant to read or change more than its user wants (prompt injection) | `aimee-mcp` has two tools, both only for reading, on a database opened for reading | `TestTheToolsAreReadOnly`, `TestReadOnlyIsReadOnly` |
| who controls an assistant | read the notes of another user | the owner comes from the settings, no tool takes one | `TestAnAssistantSeesOnlyItsOwner` |
| who has a copy of the database | get the passwords | Argon2id with salt | `TestPasswordGetsAnAnswerAndNoHash`, `TestPasswords` |

## What we accept

- The service in `embed/` and the model behind it see every note and every question in full. Both have no login and keep nothing on the disk. They listen on this computer only, or in containers on a network that has no way out and that only `aimeed` shares (`inside` in `compose.yaml`). The model server may hold the last texts in its memory.
- The language model sees each question and up to five notes. On this computer they stay here. A rented one means that its provider gets them, and what happens to them there is a matter of the contract.
- A planted note can still spoil the answer to a question for which it was found. Its name stands beside the answer.
- One person can use up the limit for everybody.
- A vector says a good deal about its text, so a copy of the vectors is as private as a copy of the notes. The nightly copies still have a deleted note for up to 30 days, see `docs/deleting.md`.
- Whoever administers the computer, or controls the account `aimee`, reads all notes. They are not encrypted for each person.
- What an assistant reads through `aimee-mcp`, it can pass on, to its model and through its other tools. Aimee cannot prevent that, only its user can.
- A stolen disk or copy shows all notes, unless it is encrypted. A volume is a folder on such a disk.
- Whoever may push to the repository can change the pipeline, and so can use its key and read it. With the key, they can deliver any program, and that program can read the notes.
- The provider of a rented server can read its disk and its memory. Whoever takes over the account there can delete everything or copy the disk.
- Containers share the kernel of the computer. A fault in it would be a way out of them.
- Whoever takes over a browser that is logged in is that user, for up to seven days.
- Somebody with much bandwidth can make Aimee unreachable.
