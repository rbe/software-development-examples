FROM docker.io/library/python:3.14.11-slim-trixie
WORKDIR /app
COPY pieces.py service.py ./
ENTRYPOINT ["python3", "service.py"]
