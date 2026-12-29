package sqlite

import (
	"cmp"
	"context"
	"database/sql"
	"errors"
	"fmt"
	"io/fs"
	"maps"
	"slices"

	"example.org/aimee/core"
	"example.org/aimee/nearest"
)

// The compiler checks that nothing is missing.
var _ core.Vectors = (*Store)(nil)

// Unlearned keeps the contract of core.Vectors.
func (s *Store) Unlearned(model string) ([]core.Owned, error) {
	rows, err := s.db.Query(`SELECT owner, name, title, text FROM documents WHERE owner IS NOT NULL
		AND id NOT IN (SELECT document_id FROM vectors WHERE model = ?) ORDER BY id`, model)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var notes []core.Owned
	for rows.Next() {
		var note core.Owned
		if err := rows.Scan(&note.Owner, &note.Name, &note.Title, &note.Text); err != nil {
			return nil, err
		}
		notes = append(notes, note)
	}
	return notes, rows.Err()
}

// Learned keeps the contract of core.Vectors.
func (s *Store) Learned(note core.Owned, model string, pieces []core.Piece) error {
	tx, err := s.db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback()

	// The model took its time. Is the note still there, and does it still say the same?
	var id int64
	err = tx.QueryRow("SELECT id FROM documents WHERE owner = ? AND name = ? AND title = ? AND text = ?",
		note.Owner, note.Name, note.Title, note.Text).Scan(&id)
	if errors.Is(err, sql.ErrNoRows) {
		return fmt.Errorf("note %q: %w", note.Name, fs.ErrNotExist)
	}
	if err != nil {
		return err
	}
	if _, err := tx.Exec("DELETE FROM vectors WHERE document_id = ?", id); err != nil {
		return err
	}
	for number, piece := range pieces {
		if _, err := tx.Exec(`INSERT INTO vectors (document_id, piece, model, start, length, vector)
			VALUES (?, ?, ?, ?, ?, ?)`, id, number, model, piece.Start, piece.Length, nearest.Bytes(piece.Vector)); err != nil {
			return err
		}
	}
	return tx.Commit()
}

// stored is one row of the table vectors, without the vector itself.
type stored struct {
	document      int64
	start, length int
}

// Nearest keeps the contract of core.Vectors.
func (s *Store) Nearest(owner core.Owner, model string, vector core.Vector, count int) ([]core.Near, error) {
	// All questions of one search see the same state of the database.
	tx, err := s.db.BeginTx(context.Background(), &sql.TxOptions{ReadOnly: true})
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()

	pieces, vectors, err := all(tx, owner, model, 4*len(vector))
	if err != nil {
		return nil, err
	}
	return best(tx, pieces, vectors, []core.Vector{vector}, 0, count)
}

// all returns the pieces of one owner, and their vectors one after the other.
func all(tx *sql.Tx, owner core.Owner, model string, size int) (pieces []stored, vectors []byte, err error) {
	rows, err := tx.Query(`SELECT document_id, start, length, vector
		FROM vectors JOIN documents ON documents.id = document_id
		WHERE owner = ? AND model = ? AND length(vector) = ?`, owner, model, size)
	if err != nil {
		return nil, nil, err
	}
	defer rows.Close()
	for rows.Next() {
		var piece stored
		var vector sql.RawBytes
		if err := rows.Scan(&piece.document, &piece.start, &piece.length, &vector); err != nil {
			return nil, nil, err
		}
		pieces, vectors = append(pieces, piece), append(vectors, vector...)
	}
	return pieces, vectors, rows.Err()
}

// best returns the documents with the highest scores against any of the wanted vectors, each with its
// best piece. The document except is left out.
func best(tx *sql.Tx, pieces []stored, vectors []byte, wanted []core.Vector, except int64, count int) ([]core.Near, error) {
	found := map[int64]core.Near{}
	for _, vector := range wanted {
		scores, err := nearest.Scores(vector, vectors)
		if err != nil {
			return nil, err
		}
		for i, piece := range pieces {
			score := float64(scores[i])
			if old, known := found[piece.document]; piece.document != except && (!known || score > old.Score) {
				found[piece.document] = core.Near{Start: piece.start, Length: piece.length, Score: score}
			}
		}
	}
	order := slices.SortedFunc(maps.Keys(found), func(a, b int64) int {
		return cmp.Or(cmp.Compare(found[b].Score, found[a].Score), cmp.Compare(a, b))
	})
	var result []core.Near
	for _, id := range order[:min(len(order), count)] {
		near := found[id]
		if err := tx.QueryRow("SELECT name, title, text FROM documents WHERE id = ?", id).
			Scan(&near.Name, &near.Title, &near.Text); err != nil {
			return nil, err
		}
		result = append(result, near)
	}
	return result, nil
}

// Similar keeps the contract of core.Vectors.
func (s *Store) Similar(owner core.Owner, name string, count int) ([]core.Near, error) {
	tx, err := s.db.BeginTx(context.Background(), &sql.TxOptions{ReadOnly: true})
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()

	rows, err := tx.Query(`SELECT documents.id, model, vector FROM vectors JOIN documents ON documents.id = document_id
		WHERE owner = ? AND name = ?`, owner, name)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var own int64
	var model string
	var wanted []core.Vector
	for rows.Next() {
		var vector []byte
		if err := rows.Scan(&own, &model, &vector); err != nil {
			return nil, err
		}
		wanted = append(wanted, nearest.Vector(vector))
	}
	if err := rows.Err(); err != nil || wanted == nil {
		return nil, err
	}
	pieces, vectors, err := all(tx, owner, model, 4*len(wanted[0]))
	if err != nil {
		return nil, err
	}
	return best(tx, pieces, vectors, wanted, own, count)
}
