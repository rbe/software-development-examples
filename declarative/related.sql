-- Which notes belong together, in SQL.
CREATE TABLE mentions (note TEXT, topic TEXT);

INSERT INTO mentions VALUES
    ('heating', 'valve'),
    ('heating', 'cellar'),
    ('heating', 'paint'),
    ('main_valve', 'valve'),
    ('hall_paint', 'paint'),
    ('hall_paint', 'cellar'),
    ('winter_terrace', 'terrace'),
    ('terrace_boards', 'terrace'),
    ('roof_cafe', 'terrace'),
    ('roof_cafe', 'library'),
    ('library_card', 'library'),
    ('flowers', 'jana'),
    ('books', 'jana');

-- Two notes are related if they mention the same topic.
SELECT DISTINCT a.note, b.note
FROM mentions AS a JOIN mentions AS b ON a.topic = b.topic
WHERE a.note < b.note
ORDER BY a.note, b.note;
