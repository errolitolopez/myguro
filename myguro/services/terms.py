"""The terms of a school year: everyone reads them (for the term filters), the admin sets them."""

from myguro.config import school_today
from myguro.domain.terms import MAX_TERMS_PER_YEAR, check_term, current_term, parse_term_filter, term_for_day
from myguro.errors import NotFoundError, ValidationError
from myguro.services.base import Service


def term_json(row):
    return {"id": row["id"], "name": row["name"], "start_day": row["start_day"], "end_day": row["end_day"]}


class TermService(Service):
    def overview(self, year_id=None):
        """The terms of the year this person is looking at (or year_id), in order, with:
        current_id = the term that has today, which the term filters open on (None in a break, in a past year,
        or with no terms); default_id = the term new work goes into today (in a break, the next term)."""
        year_id = year_id or self.year_id()
        rows = self.terms.for_year(year_id)
        this_year = year_id == self.years.current_id()
        today = school_today().isoformat()
        current = current_term(rows, today) if this_year else None
        default = term_for_day(rows, today) if this_year else None
        return {"year_id": year_id, "terms": [term_json(row) for row in rows],
                "current_id": current["id"] if current else None, "default_id": default["id"] if default else None}

    def default_term_id(self, year_id):
        """The term new work given today goes into, or None when the year has no terms."""
        term = term_for_day(self.terms.for_year(year_id), school_today().isoformat())
        return term["id"] if term else None

    def filter_for(self, value, year_id):
        """A term filter from a request (parse_term_filter) checked against the year's terms, and what to call it:
        ("all", None), ("none", {"id": None, "name": "No term"}) or (id, {"id", "name", "start_day", "end_day"})."""
        term_filter = parse_term_filter(value)
        if term_filter == "all":
            return term_filter, None
        if term_filter == "none":
            return term_filter, {"id": None, "name": "No term"}
        row = self.terms.get(term_filter)
        if row is None or row["school_year_id"] != year_id:
            raise ValidationError("Choose a term from the list.")
        return term_filter, term_json(row)

    def check_in_year(self, term_id, year_id):
        """A term id posted for work in this year: the id, or None for "no term". Refuses another year's term."""
        if term_id is None:
            return None
        row = self.terms.get(term_id) if isinstance(term_id, int) and not isinstance(term_id, bool) else None
        if row is None or row["school_year_id"] != year_id:
            raise ValidationError("Choose a term from the list.")
        return row["id"]

    def add(self, data):
        """Admin: add a term to the year being looked at. Returns the overview."""
        year_id = self.year_id()
        name, start_day, end_day = self.check(data, year_id)
        if len(self.terms.for_year(year_id)) >= MAX_TERMS_PER_YEAR:
            raise ValidationError(f"A school year can have at most {MAX_TERMS_PER_YEAR} terms.")
        term_id = self.terms.create(year_id, name, start_day, end_day)
        self.log("term.added", "settings", f"Added the term {name} ({start_day} to {end_day}).", ("term", term_id, name))
        self.commit()
        return self.overview(year_id)

    def update(self, term_id, data):
        """Admin: change a term's name or days. The work already in it stays in it."""
        row = self.term_or_404(term_id)
        name, start_day, end_day = self.check(data, row["school_year_id"], term_id)
        self.terms.update(term_id, name, start_day, end_day)
        self.log("term.updated", "settings", f"Changed the term {row['name']} to {name} ({start_day} to {end_day}).",
                 ("term", term_id, name))
        self.commit()
        return self.overview(row["school_year_id"])

    def delete(self, term_id):
        """Admin: remove a term. The work given in it is kept, with no term."""
        row = self.term_or_404(term_id)
        moved = self.terms.count_assignments(term_id)
        self.terms.delete(term_id)
        self.log("term.deleted", "settings", f"Removed the term {row['name']}"
                 + (f"; {moved} given activities now have no term." if moved else "."), ("term", term_id, row["name"]))
        self.commit()
        return self.overview(row["school_year_id"])

    def check(self, data, year_id, term_id=None):
        """(name, start_day, end_day), checked against the year's other terms."""
        name, start_day, end_day = check_term(data)
        if self.terms.name_taken(year_id, name, term_id):
            raise ValidationError(f"There is already a term named {name}.")
        other = self.terms.overlapping(year_id, start_day, end_day, term_id)
        if other:
            raise ValidationError(f"The days overlap with {other['name']} ({other['start_day']} to {other['end_day']}).")
        return name, start_day, end_day

    def term_or_404(self, term_id):
        row = self.terms.get(term_id)
        if row is None:
            raise NotFoundError("Term not found.")
        return row
