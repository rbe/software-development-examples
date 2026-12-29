package sqlite

import (
	"database/sql"
	"fmt"
)

// Each step brings the schema from one version to the next. Steps that have been
// delivered are never changed: a new step comes at the end.
var migrations = []string{
	`CREATE TABLE documents (
		id    INTEGER PRIMARY KEY,
		name  TEXT NOT NULL UNIQUE,
		title TEXT NOT NULL,
		text  TEXT NOT NULL,
		date  TEXT -- 2026-05-14, or NULL
	);
	CREATE TABLE words (
		word        TEXT NOT NULL,
		document_id INTEGER NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
		count       INTEGER NOT NULL,
		PRIMARY KEY (word, document_id)
	);
	CREATE INDEX words_by_document ON words (document_id);`,

	`ALTER TABLE documents ADD COLUMN origin TEXT NOT NULL DEFAULT 'folder';`,

	`CREATE TABLE users (
		id       INTEGER PRIMARY KEY,
		name     TEXT NOT NULL UNIQUE,
		password TEXT NOT NULL -- a hash
	);
	CREATE TABLE tokens (
		hash    TEXT PRIMARY KEY,
		kind    TEXT NOT NULL CHECK (kind IN ('session', 'device')),
		user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
		expires INTEGER NOT NULL -- seconds since 1970
	);
	CREATE TABLE identities (
		issuer  TEXT NOT NULL,
		subject TEXT NOT NULL,
		user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
		PRIMARY KEY (issuer, subject)
	);`,

	// SQLite cannot change a UNIQUE, so both tables are made anew. A note without an owner is
	// one from before this step. Nobody sees it until GiveFolder.
	`CREATE TABLE new_documents (
		id     INTEGER PRIMARY KEY,
		owner  INTEGER REFERENCES users (id) ON DELETE CASCADE,
		name   TEXT NOT NULL,
		title  TEXT NOT NULL,
		text   TEXT NOT NULL,
		date   TEXT, -- 2026-05-14, or NULL
		origin TEXT NOT NULL DEFAULT 'folder',
		UNIQUE (owner, name)
	);
	INSERT INTO new_documents SELECT id, NULL, name, title, text, date, origin FROM documents;
	CREATE TABLE new_words (
		word        TEXT NOT NULL,
		document_id INTEGER NOT NULL REFERENCES new_documents (id) ON DELETE CASCADE,
		count       INTEGER NOT NULL,
		PRIMARY KEY (word, document_id)
	);
	INSERT INTO new_words SELECT word, document_id, count FROM words;
	DROP TABLE words;
	DROP TABLE documents;
	ALTER TABLE new_documents RENAME TO documents;
	ALTER TABLE new_words RENAME TO words;
	CREATE INDEX words_by_document ON words (document_id);`,

	// A vector is as private as its note, and goes with it.
	`CREATE TABLE vectors (
		document_id INTEGER NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
		piece       INTEGER NOT NULL, -- 0, 1, 2 ...
		model       TEXT NOT NULL,
		start       INTEGER NOT NULL, -- in characters of the text
		length      INTEGER NOT NULL,
		vector      BLOB NOT NULL,    -- four bytes for each number
		PRIMARY KEY (document_id, piece)
	);`,

	// Only numbers: what was asked, and by whom, is nobody's business.
	`CREATE TABLE questions (
		day      TEXT PRIMARY KEY,
		asked    INTEGER NOT NULL,
		answered INTEGER NOT NULL DEFAULT 0,
		unknown  INTEGER NOT NULL DEFAULT 0,
		read     INTEGER NOT NULL DEFAULT 0, -- tokens
		written  INTEGER NOT NULL DEFAULT 0
	);`,

	// A copy from before a deletion still has the note. So each note gets a random number, and the numbers of
	// deleted notes are kept. Triggers do it, so that no way of deleting can forget it.
	`ALTER TABLE documents ADD COLUMN key TEXT;
	UPDATE documents SET key = lower(hex(randomblob(16)));
	CREATE UNIQUE INDEX documents_by_key ON documents (key);
	CREATE TABLE deleted (key TEXT PRIMARY KEY);
	CREATE TRIGGER number_new AFTER INSERT ON documents BEGIN
		UPDATE documents SET key = lower(hex(randomblob(16))) WHERE id = new.id;
	END;
	CREATE TRIGGER remember_deleted AFTER DELETE ON documents BEGIN
		INSERT INTO deleted (key) VALUES (old.key);
	END;`,
}

// migrate runs the steps that this database does not have yet.
func migrate(db *sql.DB) error {
	var version int
	if err := db.QueryRow("PRAGMA user_version").Scan(&version); err != nil {
		return err
	}
	if version > len(migrations) {
		return fmt.Errorf("the database has version %d, this program knows only %d", version, len(migrations))
	}
	for i, step := range migrations[version:] {
		if err := apply(db, step, version+i+1); err != nil {
			return fmt.Errorf("migration %d: %w", version+i+1, err)
		}
	}
	return nil
}

func apply(db *sql.DB, step string, version int) error {
	tx, err := db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback()

	if _, err := tx.Exec(step); err != nil {
		return err
	}
	// PRAGMA takes no placeholder. version is a number from this program.
	if _, err := tx.Exec(fmt.Sprintf("PRAGMA user_version = %d", version)); err != nil {
		return err
	}
	return tx.Commit()
}
