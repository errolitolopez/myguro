import json
import re

from myguro.domain.schedule_import import tidy
from myguro.errors import NotFoundError, ValidationError
from myguro.schedule_docx import clean_letterhead, sections_docx_bytes, teachers_docx_bytes
from myguro.services.schedule import ScheduleService

MAX_CELL_LENGTH = 300
PERSON_FIELDS = ("name", "position", "eligibility", "prc", "years", "status", "employee", "official", "other")
# The rows of the "Heading and signatories" sheet -> their key. The signatories have a position too.
ITEMS = {"Term": "term", "Note under the timetable": "note", "Prepared by": "prepared", "Noted by": "noted",
         "Recommending approval": "recommending", "Approved by": "approved"}
SIGNATORIES = ("prepared", "noted", "recommending", "approved")


def split_times(text, days):
    """"6-12:15" -> the same for every school day; "a, b, c, d, e" -> each day's own; another number of them -> None."""
    times = [part.strip() for part in text.split(",")]
    if len(times) == 1:
        return times * days
    return times if len(times) == days else None


def split_other(text):
    """"Adviser 12-A; Preparation: 600" -> [("Adviser 12-A", None), ("Preparation", 600)]."""
    found = []
    for part in filter(None, (piece.strip() for piece in re.split(r"[;\n]", text))):
        match = re.fullmatch(r"(.+?)\s*:\s*(\d+)", part)
        found.append((match[1], int(match[2])) if match else (part, None))
    return found


class ScheduleWordService(ScheduleService):
    """The Word files of the timetable: the details and the letterhead they need, and making them. Admin only."""

    def details(self):
        """{"people": {teacher: {field: text}}, "items": {key: [text, position]}, "subjects": {subject: full name}}."""
        saved = self.schedule.word("details")
        return json.loads(saved) if saved else {"people": {}, "items": {}, "subjects": {}}

    def status(self):
        """What the admin's window shows: how many teachers have details, and whether there is a letterhead."""
        people = self.details()["people"]
        names = [tidy(row["name"]) for row in self.schedule.teachers()]
        return {"teachers": len(names), "with_details": sum(1 for name in names if name in people),
                "letterhead": self.schedule.word("letterhead") is not None}

    # --- the details file ------------------------------------------------------------------------------

    def details_rows(self):
        """The rows of the details form: every teacher and subject of the schedule, with what is saved."""
        saved = self.details()
        subjects = sorted({row["subject"] for row in self.schedule.assignments()})
        return {
            "people": [{"teacher": row["name"], **saved["people"].get(tidy(row["name"]), {})} for row in self.schedule.teachers()],
            "items": [{"item": item, "text": saved["items"].get(key, ["", ""])[0], "position": saved["items"].get(key, ["", ""])[1]}
                      for item, key in ITEMS.items()],
            "subjects": [{"subject": subject, "name": saved["subjects"].get(subject, "")} for subject in subjects],
        }

    def save_details(self, rows, titles):
        """Replace the details with an uploaded file's. The timetable is not touched. Returns {"errors"}; any error:
        nothing is saved."""
        errors, days = [], self.week.day_count

        def problem(where, message):
            errors.append({"sheet": titles[where[0]], "row": where[1], "message": message})

        keys = {tidy(item): key for item, key in ITEMS.items()}
        details = {"people": {}, "items": {}, "subjects": {}}
        for sheet, sheet_rows in rows.items():
            for number, row in sheet_rows:
                if max(len(value) for value in row.values()) > MAX_CELL_LENGTH:
                    problem((sheet, number), f"Write at most {MAX_CELL_LENGTH} characters in a cell.")
        for number, row in rows["people"]:
            if not tidy(row["teacher"]):
                problem(("people", number), "Write the teacher's name.")
            if row["official"] and split_times(row["official"], days) is None:
                problem(("people", number), f"Write one official time, or {days} with a comma between them.")
            person = {field: row[field] for field in PERSON_FIELDS if row[field]}
            if person:
                details["people"][tidy(row["teacher"])] = person
        for number, row in rows["items"]:
            key = keys.get(tidy(row["item"]))
            if key is None:
                problem(("items", number), "Keep the first column of this sheet as it is in the form.")
            else:
                details["items"][key] = [row["text"], row["position"]]
        for _, row in rows["subjects"]:
            if row["subject"] and row["name"]:
                details["subjects"][tidy(row["subject"])] = row["name"]
        if not errors:
            self.schedule.set_word("details", json.dumps(details, ensure_ascii=False))
            self.log("schedule.word_details", "settings", "Changed the details of the schedule's Word files.")
            self.commit()
        return {"errors": errors}

    def save_letterhead(self, content):
        self.schedule.set_word("letterhead", clean_letterhead(content))
        self.log("schedule.letterhead", "settings", "Changed the letterhead of the schedule's Word files.")
        self.commit()

    # --- the Word files ----------------------------------------------------------------------------------

    def info(self, details):
        """The heading, note and signatories every page has."""
        items = details["items"]
        return {"week": self.week, "term": items.get("term", [""])[0], "note": items.get("note", [""])[0],
                "year": self.years.get(self.years.current_id())["name"],
                **{key: tuple(items.get(key, ["", ""])) for key in SIGNATORIES}}

    def chosen(self, rows, only_id):
        """All the rows, or the one with this id."""
        if not self.schedule.slots():
            raise ValidationError("Build the schedule first.")
        rows = [row for row in rows if only_id is None or row["id"] == only_id]
        if not rows:
            raise NotFoundError("Not found.")
        return rows

    def taught_minutes(self):
        """A function: the minutes a week of an assignment. Periods can have different lengths, so its own periods in the
        timetable are added up; one that is not placed counts as the usual length."""
        week, placed = self.week, {}
        for slot in self.schedule.slots():
            placed.setdefault((slot["section_id"], slot["subject"]), []).append(week.lengths[slot["period"]])

        def minutes(item):
            found = placed.get((item["section_id"], item["subject"]), [])
            return sum(found) + (item["per_week"] - len(found)) * week.minutes

        return minutes

    def teachers_docx(self, only_id=None):
        details, week = self.details(), self.week
        assignments = self.schedule.assignments()
        minutes = self.taught_minutes()
        pages = []
        for row in self.chosen(self.schedule.teachers(), only_id):
            person = details["people"].get(tidy(row["name"]), {})
            load = {}  # (subject, sessions) -> how many sections
            for item in assignments:
                if item["teacher_id"] == row["id"]:
                    key = (item["subject"], item["per_week"])
                    count, total = load.get(key, (0, 0))
                    load[key] = (count + 1, total + minutes(item))
            pages.append({
                **{field: person.get(field, "") for field in ("position", "eligibility", "prc", "years", "status", "employee")},
                "name": person.get("name") or row["name"],
                # Times written for another number of school days: placeholders again
                "official": split_times(person.get("official", ""), week.day_count) or [""] * week.day_count,
                "other": split_other(person.get("other", "")),
                "cells": {place: (cell["subject"], f"{cell['section']} {cell['room']}".strip())
                          for place, cell in self.teacher_cells(row["id"]).items()},
                "load": [(details["subjects"].get(subject, subject), subject, count, sessions, total)
                         for (subject, sessions), (count, total) in load.items()],
            })
        return teachers_docx_bytes(self.schedule.word("letterhead"), self.info(details), pages)

    def sections_docx(self, only_id=None):
        details = self.details()
        names = {row["id"]: details["people"].get(tidy(row["name"]), {}).get("name") or row["name"]
                 for row in self.schedule.teachers()}
        short = {row["id"]: row["name"] for row in self.schedule.teachers()}
        slots, assignments = self.schedule.slots(), self.schedule.assignments()
        minutes = self.taught_minutes()
        pages = [{
            "name": row["name"], "room": row["room"], "adviser": row["adviser"],
            "cells": {(slot["day"], slot["period"]): (slot["subject"], short[slot["teacher_id"]])
                      for slot in slots if slot["section_id"] == row["id"]},
            "load": [(details["subjects"].get(item["subject"], item["subject"]), item["subject"], names[item["teacher_id"]],
                      item["per_week"], minutes(item))
                     for item in assignments if item["section_id"] == row["id"]],
        } for row in self.chosen(self.schedule.sections(), only_id)]
        return sections_docx_bytes(self.schedule.word("letterhead"), self.info(details), pages)
