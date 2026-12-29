# Aimee

Aimee finds your notes again. It searches a folder of text files on your own
computer and sends nothing anywhere.

## Start

    python3 aimee.py add "The ladder is in the shed."
    python3 aimee.py search ladder

You need Python (tested with 3.14) and a folder `notes` beside the programs. With
`--notes FOLDER` in front of the command, Aimee uses another folder.

## Change something

    python3 -m pytest

must be green before and after. The search is in `ranking.py`, the reading
and writing of files in `notes.py`.

## Decisions

- A note is a plain text file, so that it can still be read without Aimee.
- A word with one wrong letter is corrected only if exactly one known word
  fits. Otherwise Aimee would have to guess.
