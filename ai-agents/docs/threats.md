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
| without a login | guess a password | waiting after five attempts, a list of known passwords | `TestLimiter`, `TestKnownPasswords` |
| with their own website | send requests from a visitor's browser | checks of origin and host | `TestGuards` |
| who writes a note | run code in a reader's browser | templates, Content Security Policy | `TestForeignCodeIsOnlyText` |
| who writes a query | change the SQL | placeholders only | `TestAnInjectionIsOnlyAStrangeWord` |
| with a false proof from another service | log in as somebody else | signature, audience, expiry, nonce | `TestSpoiledProofs` |
| who can put files into the folder | read what only `aimeed` may read, through a link | links do not lead out of the folder | `TestALinkDoesNotLeadOutOfTheFolder` |
| who sends a prepared PDF | reach the disk or fill the memory | a fence around the library | `TestFence` |
| on the network | send or fetch changes as another device | a key, and TLS outside of this computer | `TestOverHTTP`, `TestTheKeyIsNotSentInTheOpen` |
| with another account on the computer | copy the database | rights on the file | `TestOnlyTheOwnAccountReadsTheDatabase` |
| who writes a note, for example one that was imported | use an assistant to read or change more than its user wants (prompt injection) | `aimee-mcp` has two tools, both only for reading, on a database opened for reading | `TestTheToolsAreReadOnly`, `TestReadOnlyIsReadOnly` |
| who controls an assistant | read the notes of another user | the owner comes from the settings, no tool takes one | `TestAnAssistantSeesOnlyItsOwner` |
| who has a copy of the database | get the passwords | Argon2id with salt | `TestPasswordGetsAnAnswerAndNoHash`, `TestPasswords` |

## What we accept

- Whoever administers the computer, or controls the account `aimee`, reads all notes. They are not encrypted for each person.
- What an assistant reads through `aimee-mcp`, it can pass on, to its model and through its other tools. Aimee cannot prevent that, only its user can.
- A stolen disk or copy shows all notes, unless it is encrypted.
- Whoever takes over a browser that is logged in is that user, for up to seven days.
- Somebody with much bandwidth can make Aimee unreachable.
