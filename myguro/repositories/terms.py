"""The terms of each school year."""

from myguro.repositories.base import Repository


class TermRepository(Repository):
    def for_year(self, year_id):
        """The year's terms, in the order they come."""
        return self.all("SELECT * FROM terms WHERE school_year_id = ? ORDER BY start_day, id", (year_id,))

    def get(self, term_id):
        return self.one("SELECT * FROM terms WHERE id = ?", (term_id,))

    def create(self, year_id, name, start_day, end_day):
        return self.execute("INSERT INTO terms (school_year_id, name, start_day, end_day) VALUES (?, ?, ?, ?)",
                            (year_id, name, start_day, end_day)).lastrowid

    def update(self, term_id, name, start_day, end_day):
        self.execute("UPDATE terms SET name = ?, start_day = ?, end_day = ? WHERE id = ?",
                     (name, start_day, end_day, term_id))

    def delete(self, term_id):
        """Removes the term. The work given in it is kept, with no term."""
        self.execute("UPDATE assignments SET term_id = NULL WHERE term_id = ?", (term_id,))
        self.execute("DELETE FROM terms WHERE id = ?", (term_id,))

    def overlapping(self, year_id, start_day, end_day, except_id=None):
        """A term of the year that shares a day with this range (other than except_id), or None."""
        return self.one("SELECT * FROM terms WHERE school_year_id = ? AND start_day <= ? AND end_day >= ? "
                        "AND id IS NOT ? LIMIT 1", (year_id, end_day, start_day, except_id))

    def name_taken(self, year_id, name, except_id=None):
        return self.one("SELECT 1 FROM terms WHERE school_year_id = ? AND name = ? COLLATE NOCASE AND id IS NOT ?",
                        (year_id, name, except_id)) is not None

    def count_assignments(self, term_id):
        """How many class or group assignments are in this term."""
        return self.value("SELECT COUNT(*) FROM assignments WHERE term_id = ?", (term_id,))
