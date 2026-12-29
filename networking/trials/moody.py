# Stands in for aimeed on a bad day: python3 trials/moody.py silent | half | extra | renamed
import socket
import sys

BODY = ('{"query":"beer","hits":[{"source":"2026-05-14-beer-garden.txt",'
        '"title":"Beer garden by the river","score":0.1476,"excerpt":"Cash only."}]}')

mood = sys.argv[1]
body = BODY
if mood == "extra":
    body = BODY.replace('"score"', '"date":"2026-05-14","score"')
elif mood == "renamed":
    body = BODY.replace('"title"', '"heading"')
answer = f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n{body}"

with socket.create_server(("127.0.0.1", 8081)) as door:
    print("Standing in for Aimee on port 8081:", mood, flush=True)
    while True:
        connection, _ = door.accept()
        with connection:
            print(connection.recv(4096).decode().splitlines()[0], flush=True)
            if mood == "silent":
                connection.recv(1)  # waits until the other side gives up
                continue
            if mood == "half":
                connection.sendall(answer[:-60].encode())
                connection.recv(1)
                continue
            connection.sendall(answer.encode())
