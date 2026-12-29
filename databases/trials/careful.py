# Finds the notes with a word: python3 trials/careful.py aimee.db terrace
import sqlite3
import sys

database, word = sys.argv[1:]
connection = sqlite3.connect(database)
rows = connection.execute(
    "SELECT name, count FROM words JOIN documents ON id = document_id WHERE word = ? ORDER BY name",
    (word,),
)
for name, count in rows:
    print(name, count)
connection.close()
