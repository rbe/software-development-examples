# A message queue in a file, and a worker that dies in the middle: python3 trials/jobs.py
import sqlite3

queue = sqlite3.connect(":memory:", autocommit=True)
queue.execute("CREATE TABLE jobs (id INTEGER PRIMARY KEY, note TEXT, hidden_until INTEGER DEFAULT 0)")


def put(note):
    queue.execute("INSERT INTO jobs (note) VALUES (?)", (note,))


def take(now):
    """Hands out the oldest job and hides it for 30 seconds."""
    return queue.execute(
        "UPDATE jobs SET hidden_until = ? WHERE id ="
        " (SELECT min(id) FROM jobs WHERE hidden_until <= ?) RETURNING id, note", (now + 30, now)).fetchone()


def done(job):
    queue.execute("DELETE FROM jobs WHERE id = ?", (job,))


printed, stored = [], {}


def work(now, dies=False):
    job = take(now)
    if job is None:
        print(f"{now:2} s: nothing to do")
        return
    number, note = job
    printed.append(note)  # an effect that adds up
    stored[note] = "summary of " + note  # an effect that does not
    print(f"{now:2} s: {note}" + (", and the worker dies" if dies else ""))
    if not dies:
        done(number)


put("organ.txt")
put("piano.txt")
work(0, dies=True)
work(5)
work(10)
work(31)
print(len(printed), "printed,", len(stored), "stored")
