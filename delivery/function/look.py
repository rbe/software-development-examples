"""A small job for a service that runs functions: looks at Aimee from outside."""
import os
import ssl
import time
from http.client import HTTPSConnection
from urllib.parse import urlsplit


def handle(event: dict) -> dict:
    """Says whether the login page answers, and how many days its certificate still lasts. Needs nothing from event."""
    host = urlsplit(os.environ["AIMEE_ADDRESS"]).netloc
    connection = HTTPSConnection(host, timeout=5)
    try:
        connection.connect()
        ends = ssl.cert_time_to_seconds(connection.sock.getpeercert()["notAfter"])
        connection.request("GET", "/login")
        status = connection.getresponse().status
    except OSError as error:
        return {"well": False, "problem": str(error)}
    finally:
        connection.close()
    days = int((ends - time.time()) / 86_400)
    return {"well": status == 200 and days > 14, "status": status, "days": days}
