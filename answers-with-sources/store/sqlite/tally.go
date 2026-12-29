package sqlite

import "example.org/aimee/core"

var _ core.Tally = (*Store)(nil)

// Begin keeps the contract of core.Tally. Looking and counting are one statement, so that
// two questions at the same moment cannot both be the last one.
func (s *Store) Begin(day string, limit int) error {
	result, err := s.db.Exec(`
		INSERT INTO questions (day, asked) SELECT ?, 1 WHERE ? > 0
		ON CONFLICT (day) DO UPDATE SET asked = asked + 1 WHERE asked < ?`, day, limit, limit)
	if err != nil {
		return err
	}
	if changed, err := result.RowsAffected(); err != nil || changed == 1 {
		return err
	}
	return core.ErrEnough
}

// End keeps the contract of core.Tally.
func (s *Store) End(day string, known bool, cost core.Cost) error {
	_, err := s.db.Exec(`
		UPDATE questions SET answered = answered + ?, unknown = unknown + ?, read = read + ?, written = written + ?
		WHERE day = ?`, known, !known, cost.Read, cost.Written, day)
	return err
}
