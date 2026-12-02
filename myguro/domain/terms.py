"""The rules for the terms of a school year: name and days, which term a day falls in, and DepEd's terms."""

from myguro.domain.holidays import check_day
from myguro.errors import ValidationError

MAX_NAME_LENGTH = 30
MAX_TERMS_PER_YEAR = 6  # DepEd uses 3 terms (or 4 quarters); a few more leave room for a school's own plan

# DepEd Order No. 09, s. 2026, Annex B: the three terms of SY 2026-2027 (the first day of each term to its last).
DEPED_YEAR_NAME = "2026-2027"
DEPED_TERMS = [
    ("Term 1", "2026-06-08", "2026-09-15"),
    ("Term 2", "2026-09-16", "2026-12-18"),
    ("Term 3", "2027-01-04", "2027-04-08"),
]


def check_term(data):
    """(name, start_day, end_day) of a term from the request. Raises ValidationError with a short message."""
    name = " ".join(data.get("name").split()) if isinstance(data.get("name"), str) else ""
    if not name:
        raise ValidationError("Type the name of the term.")
    if len(name) > MAX_NAME_LENGTH:
        raise ValidationError(f"The name can be at most {MAX_NAME_LENGTH} characters.")
    start_day = check_day(data.get("start_day"))
    end_day = check_day(data.get("end_day"))
    if end_day < start_day:  # ISO days sort like dates
        raise ValidationError("The end date cannot be before the start date.")
    return name, start_day, end_day


def term_for_day(terms, day):
    """The term (a row with id, start_day, end_day) a day belongs to, from one year's terms sorted by start day:
    the term that has the day; on a break between terms, the next one (work given in the break is for the
    term that starts after it); after the last term, the last one. None when the year has no terms.
    term_for_day(terms, "2026-12-03") -> Term 2; "2026-12-28" (Christmas break) -> Term 3."""
    for term in terms:
        if day <= term["end_day"]:
            return term
    return terms[-1] if terms else None


def parse_term_filter(value):
    """A term filter from a request: "all" (or nothing) = the whole year, "none" = work with no term, else a
    term id. Returns "all", "none" or an int; ValidationError for anything else."""
    text = str(value if value is not None else "all").strip().lower()
    if text in ("", "all"):
        return "all"
    if text == "none":
        return "none"
    if text.isdigit():
        return int(text)
    raise ValidationError("Choose a term from the list.")


def in_term(term_id, term_filter):
    """Whether work in term_id (None = no term) is shown for a filter from parse_term_filter."""
    if term_filter == "all":
        return True
    if term_filter == "none":
        return term_id is None
    return term_id == term_filter


def current_term(terms, day):
    """The term that has this day, or None (a break, or no terms): the one a list opens on."""
    return next((term for term in terms if term["start_day"] <= day <= term["end_day"]), None)
