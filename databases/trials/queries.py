# Counts the queries behind one list of documents, with the number of their words: python3 trials/queries.py big.db
import sqlite3
import sys
import time


def one_by_one(connection):
    found = []
    for id, name in connection.execute("SELECT id, name FROM documents ORDER BY id").fetchall():
        row = connection.execute("SELECT sum(count) FROM words WHERE document_id = ?", (id,)).fetchone()
        found.append((name, row[0]))
    return found


def at_once(connection):
    return connection.execute("""
        SELECT name, sum(count)
        FROM documents LEFT JOIN words ON document_id = documents.id
        GROUP BY documents.id ORDER BY documents.id""").fetchall()


connection = sqlite3.connect(sys.argv[1])
results = []
for way in (one_by_one, at_once):
    queries = []
    connection.set_trace_callback(queries.append)
    results.append(way(connection))
    connection.set_trace_callback(None)
    start = time.perf_counter()
    way(connection)
    print(f"{way.__name__}, queries: {len(queries)}, {(time.perf_counter() - start) * 1000:.0f} ms")
print("same list:", results[0] == results[1])
connection.close()
