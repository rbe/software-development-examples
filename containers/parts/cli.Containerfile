# The solution of part D: Aimee for the command line. It also needs two more lines in .containerignore:
# !*.py and !cmd/aimee-query
FROM docker.io/library/golang:1.26.12-trixie AS build
WORKDIR /src
COPY go.mod go.sum ./
COPY query query
COPY cmd/aimee-query cmd/aimee-query
RUN CGO_ENABLED=0 go build -o /out/ ./cmd/aimee-query

FROM docker.io/library/python:3.14.11-slim-trixie
WORKDIR /app
COPY aimee.py text.py notes.py index.py model.py ranking.py ./
COPY --from=build /out/aimee-query bin/
ENTRYPOINT ["python3", "aimee.py", "--notes", "/notes"]
