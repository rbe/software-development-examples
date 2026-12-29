-- One question for 5,000 invented lines, answered in three ways.
CREATE TABLE mentions (note INTEGER, topic TEXT);
INSERT INTO mentions SELECT value, 'Topic ' || (value % 1000) FROM generate_series(1, 5000);

.print The topics as they are:
EXPLAIN QUERY PLAN
SELECT count(*) FROM mentions AS a JOIN mentions AS b ON a.topic = b.topic WHERE a.note < b.note;
.timer on
SELECT count(*) FROM mentions AS a JOIN mentions AS b ON a.topic = b.topic WHERE a.note < b.note;
.timer off

.print In lower case:
EXPLAIN QUERY PLAN
SELECT count(*) FROM mentions AS a JOIN mentions AS b ON lower(a.topic) = lower(b.topic) WHERE a.note < b.note;
.timer on
SELECT count(*) FROM mentions AS a JOIN mentions AS b ON lower(a.topic) = lower(b.topic) WHERE a.note < b.note;
.timer off

.print In lower case, with an index:
CREATE INDEX by_topic ON mentions (lower(topic));
EXPLAIN QUERY PLAN
SELECT count(*) FROM mentions AS a JOIN mentions AS b ON lower(a.topic) = lower(b.topic) WHERE a.note < b.note;
.timer on
SELECT count(*) FROM mentions AS a JOIN mentions AS b ON lower(a.topic) = lower(b.topic) WHERE a.note < b.note;
