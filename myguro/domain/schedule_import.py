"""Turning the rows of the schedule Excel file into sections, teachers and subjects, with every problem found.

No Flask, no SQL and no Excel: it gets rows of text (schedule_excel.py reads them) and returns plain data.
"""

import re
from difflib import get_close_matches

from myguro.domain.schedule import open_periods
from myguro.domain.schedule_input import MAX_NAME_LENGTH, MAX_SHORT_LENGTH
from myguro.domain.schedule_week import DAY_NAMES, make_week
from myguro.errors import ValidationError

EXAMPLE_MARK = "(example)"  # a row with this in it shows how to fill the form, and is skipped
ALL_SECTIONS = re.compile(r"ALL(?: GRADE (\d+))?(?: SECTIONS?)?")
TIME = re.compile(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*([AP]M)?", re.IGNORECASE)
SAME_NAME = 0.85  # how alike two names must be to ask if one is a typing mistake (0 to 1)


def tidy(text):
    """One way to write a name: "12- hope " -> "12-HOPE", "Gen  Math" -> "GEN MATH"."""
    text = " ".join(str(text or "").replace("–", "-").replace("—", "-").split())
    return re.sub(r"\s*-\s*", "-", text).upper()


def split_list(text):
    """"PHILO, CPAR; PE" -> ["PHILO", "CPAR", "PE"]."""
    return [item for item in (tidy(part) for part in re.split(r"[,;\n]", text or "")) if item]


def parse_days(text):
    """"Mon to Wed", "Thu, Fri" or "Monday" -> [0, 1, 2] (0 = Monday ... 6 = Sunday); None when it can't be read."""
    text = re.sub(r"\b(TO|THRU)\b", "-", tidy(text))
    days = set()
    for part in re.split(r"[,;/&]|\bAND\b", text):
        ends = [_day(name) for name in part.split("-")]
        if None in ends or len(ends) > 2 or ends[0] > ends[-1]:
            return None
        days.update(range(ends[0], ends[-1] + 1))
    return sorted(days)


def _day(name):
    name = name.strip().rstrip(".")
    if len(name) < 3:
        return None
    # "THURS" and "TUES" are fine too: the first letters of the day
    return next((day for day, full in enumerate(DAY_NAMES) if full.upper().startswith(name)), None)


def parse_periods(text, count):
    """"6", "4-6", "1, 2" or "All" -> [5], counted from 0, for a day of `count` periods; None when it can't be read."""
    text = tidy(text)
    if text == "ALL":
        return list(range(count))
    periods = set()
    for part in re.split(r"[,;&]", text):
        ends = [end.strip() for end in part.split("-")]
        if len(ends) > 2 or not all(end.isdecimal() and 1 <= int(end) <= count for end in ends):
            return None
        if int(ends[0]) > int(ends[-1]):
            return None
        periods.update(range(int(ends[0]) - 1, int(ends[-1])))
    return sorted(periods)


def parse_whole(text, low, high):
    """"5" -> 5, or None when it is not a whole number from low to high."""
    return int(text) if text.isdecimal() and low <= int(text) <= high else None


def clock(text):
    """"06:50:00", "6:50" or "6:50 AM" -> "6:50" (24 hours), or None."""
    match = TIME.fullmatch(text.strip())
    if not match:
        return None
    hour, minute, half = int(match[1]), match[2], (match[3] or "").upper()
    if half:
        hour = hour % 12 + (12 if half == "PM" else 0)
    return f"{hour}:{minute}"


class ScheduleFile:
    """Reads the rows once and keeps what it found: sections, teachers, assignments, errors and warnings.

    rows: {"load", "sections", "hours", "limits", "rules"}, each a list of (row number, {field: text}).
    titles: the sheet name of each, to say where a problem is.
    accounts: {username in lowercase: user id} of the teacher accounts that can be linked.
    week: the school's days and class hours now, kept when the file has none; self.week is the one to use after reading.
    """

    def __init__(self, rows, titles, accounts, week):
        self.week = week
        self.titles = titles
        self.accounts = accounts
        self.errors, self.warnings = [], []
        self.sections = {}  # name -> {"name", "grade", "strand", "room", "adviser", "subjects", "where"}
        self.teachers = {}  # name -> {"name", "user_id", "max_gap", "max_per_day", "blocked", "where"}
        self.assignments = {}  # (section, subject) -> {"section", "subject", "teacher", "per_week", "days", ...}
        self.read_hours(rows["hours"])  # first: the other sheets count in its days and periods
        self.read_sections(rows["sections"])
        self.read_load(rows["load"])
        self.read_limits(rows["limits"])
        self.read_rules(rows["rules"])
        self.compare()
        self.errors.sort(key=self.order)
        self.warnings.sort(key=self.order)

    def order(self, item):
        return (list(self.titles.values()).index(item["sheet"]), item["row"] or 0)

    def add(self, found, where, message):
        """Keep a problem of a row: where = (sheet key, row number, or None when it is about the whole sheet)."""
        item = {"sheet": self.titles[where[0]], "row": where[1], "message": message}
        if item not in found:
            found.append(item)

    def filled(self, key, rows, first):
        """The rows that are not examples. In the load, a row with no teacher belongs to the example above it."""
        example = False
        for number, row in rows:
            if row[first] or key != "load":
                example = any(EXAMPLE_MARK in value.lower() for value in row.values())
            if not example:
                yield (key, number), row

    # --- the sheets ------------------------------------------------------------------------------

    def read_sections(self, rows):
        def problem(where, message):
            self.add(self.errors, where, message)

        for where, row in self.filled("sections", rows, "section"):
            name = tidy(row["section"])
            if not name:
                problem(where, "Write the section name.")
                continue
            if name in self.sections:
                problem(where, f"{name} is written twice.")
                continue
            if len(name) > MAX_NAME_LENGTH or len(row["adviser"]) > MAX_NAME_LENGTH:
                problem(where, f"A name can be at most {MAX_NAME_LENGTH} characters.")
            if max(len(row[field]) for field in ("grade", "strand", "room")) > MAX_SHORT_LENGTH:
                problem(where, f"Grade, strand and room can be at most {MAX_SHORT_LENGTH} characters.")
            self.sections[name] = {"name": name, "grade": row["grade"], "strand": tidy(row["strand"]), "room": row["room"],
                                   "adviser": row["adviser"], "subjects": split_list(row["subjects"]), "where": where}
        if not self.sections:
            problem(("sections", None), "There are no sections.")

    def read_load(self, rows):
        def problem(where, message):
            self.add(self.errors, where, message)

        teacher, week = "", self.week
        for where, row in self.filled("load", rows, "teacher"):
            teacher = tidy(row["teacher"]) or teacher  # a blank name is the same teacher as the row above
            if not any(row[field] for field in ("subject", "count", "per_week", "sections")):
                if teacher and row["teacher"]:  # a name alone: a teacher with no subjects (yet)
                    if len(teacher) > MAX_NAME_LENGTH:
                        problem(where, f"A name can be at most {MAX_NAME_LENGTH} characters.")
                    self.add_teacher(teacher, where)
                continue
            subject = tidy(row["subject"])
            if not teacher:
                problem(where, "Write the teacher's name.")
                continue
            if not subject:
                problem(where, "Write the subject.")
                continue
            if len(teacher) > MAX_NAME_LENGTH:
                problem(where, f"A name can be at most {MAX_NAME_LENGTH} characters.")
            if len(subject) > MAX_SHORT_LENGTH:
                problem(where, f"A subject can be at most {MAX_SHORT_LENGTH} characters. Use a shorter name.")
            if row["minutes"] and row["minutes"] != str(week.minutes):
                self.add(self.warnings, where, f"A period is {week.minutes} minutes. The minutes in this row are not used.")
            self.add_teacher(teacher, where)
            per_week = parse_whole(row["per_week"], 1, week.slots)
            if per_week is None:
                problem(where, f"Sessions a week must be a whole number from 1 to {week.slots}.")
                continue
            per_day = parse_whole(row["per_day"], 1, week.period_count) if row["per_day"] else None
            if row["per_day"] and per_day is None:
                problem(where, f"Sessions a day must be a whole number from 1 to {week.period_count}.")
            names = self.load_sections(where, row["sections"])
            if not names:
                continue
            if row["count"] and row["count"] != str(len(names)):
                problem(where, f"The number of sections is {row['count']} but {len(names)} are listed.")
            for name in names:
                taken = self.assignments.get((name, subject))
                if taken:
                    problem(where, f"{name} already has {subject}, with {taken['teacher']}.")
                    continue
                self.assignments[(name, subject)] = {"section": name, "subject": subject, "teacher": teacher,
                                                     "per_week": per_week, "per_day": per_day, "days": [], "days_must": True, "periods": [],
                                                     "where": where}
        if not self.assignments and not self.errors:
            problem(("load", None), "There are no subjects.")

    def add_teacher(self, name, where):
        self.teachers.setdefault(name, {"name": name, "user_id": None, "max_gap": None, "max_per_day": None,
                                        "blocked": set(), "where": where})

    def load_sections(self, where, text):
        """The names in a "Which sections" cell ("ALL GRADE 12 SECTIONS" too); [] after noting a problem."""
        def problem(where, message):
            self.add(self.errors, where, message)

        names = list(dict.fromkeys(split_list(text)))
        if not names:
            problem(where, "Write which sections.")
            return []
        everyone = ALL_SECTIONS.fullmatch(names[0]) if len(names) == 1 else None
        if everyone:
            names = [name for name, section in self.sections.items()
                     if not everyone[1] or re.sub(r"\D", "", section["grade"]) == everyone[1]]
            if not names:
                problem(where, "There are no sections of that grade.")
            return names
        for name in names:
            if name not in self.sections:
                problem(where, f"{name} is not in the Sections sheet.")
        return [name for name in names if name in self.sections]

    def read_hours(self, rows):
        """The school's days and class hours. A grade or some days with other hours is an error: every section has the same."""
        def problem(where, message):
            self.add(self.errors, where, message)

        groups = {}  # each grade and days has its own list of periods
        for where, row in self.filled("hours", rows, "period"):
            if tidy(row["period"]).startswith("PERIOD"):
                groups.setdefault((tidy(row["grade"]), tidy(row["days"])), []).append((where, row))
        days, times = set(), None
        for (_, day_text), periods in groups.items():
            first = periods[0][0]
            chosen = parse_days(day_text) if day_text else list(self.week.days)
            found = [(clock(row["start"]), clock(row["end"])) for _, row in periods]
            wrong = next((where for (where, _), pair in zip(periods, found) if None in pair), None)
            if chosen is None:
                problem(first, "Write the days like Mon, Tue, Wed or Mon to Wed.")
            elif wrong:
                problem(wrong, "Write the start and end time of every period.")
            elif times is not None and found != times:
                problem(first, "Every grade and every day must have the same class hours.")
            else:
                days.update(chosen)
                times = found
        if times and not self.errors:
            try:
                self.week = make_week(sorted(days), times)
            except ValidationError as error:
                problem(("hours", None), error.message)

    def read_limits(self, rows):
        def problem(where, message):
            self.add(self.errors, where, message)

        seen, linked, periods_a_day = set(), set(), self.week.period_count
        for where, row in self.filled("limits", rows, "teacher"):
            name = tidy(row["teacher"])
            if not name:
                problem(where, "Write the teacher's name.")
                continue
            teacher = self.teachers.get(name)
            if teacher is None:
                problem(where, f"{name} is not in the Teaching load sheet.")
                continue
            if name in seen:
                problem(where, f"{name} is written twice.")
                continue
            seen.add(name)
            for number, day in enumerate(DAY_NAMES):
                text = row[f"day{number}"]
                if text and number not in self.week.days:
                    self.add(self.warnings, where, f"{day} is not a school day in the Class hours sheet. It is not used.")
                elif text:
                    periods = parse_periods(text, periods_a_day)
                    if periods is None:
                        problem(where, f"{day}: write period numbers from 1 to {periods_a_day}, such as 6 or 4-6, or All.")
                        continue
                    teacher["blocked"].update((self.week.days.index(number), period) for period in periods)
            for field, low in (("max_per_day", 1), ("max_gap", 0)):
                if row[field]:
                    teacher[field] = parse_whole(row[field], low, periods_a_day)
                    if teacher[field] is None:
                        problem(where, f"Most periods a day and longest gap must be whole numbers up to {periods_a_day}.")
            username = row["username"].lower()
            if username:
                user_id = self.accounts.get(username)
                if user_id is None:
                    problem(where, f"There is no active teacher account with the username {username}.")
                elif user_id in linked:
                    problem(where, f"The username {username} is used twice.")
                linked.add(user_id)
                teacher["user_id"] = user_id

    def read_rules(self, rows):
        """Days, periods or both for a subject. A rule for a section wins over one for its strand."""
        def problem(where, message):
            self.add(self.errors, where, message)

        strands = {section["strand"] for section in self.sections.values() if section["strand"]}
        by = {}  # (section, subject) -> "section" or "strand": where its rule came from
        for where, row in self.filled("rules", rows, "target"):
            subject, mode = tidy(row["subject"]), tidy(row["mode"]) or "MUST"
            only = parse_periods(row["periods"], self.week.period_count) if row["periods"] else []
            days = [] if only and not row["days"] else parse_days(row["days"])  # periods alone: on any day
            if only is None:
                problem(where, f"Periods: write period numbers from 1 to {self.week.period_count}, such as 1, 2 or 4-6.")
                continue
            if days is None:
                problem(where, "Write the days like Mon, Tue, Wed or Mon to Wed.")
            elif set(days) - set(self.week.days):
                day = next(DAY_NAMES[day] for day in days if day not in self.week.days)
                problem(where, f"{day} is not a school day in the Class hours sheet.")
                continue
            else:
                days = [self.week.days.index(day) for day in days]
            if mode not in ("MUST", "PREFER"):
                problem(where, "Choose Must or Prefer.")
            targets = split_list(row["target"])
            if not targets or not subject:
                problem(where, "Write the section or strand and the subject.")
            if days is None or mode not in ("MUST", "PREFER") or not targets or not subject:
                continue
            for target in targets:
                kind = "section" if target in self.sections else "strand"
                if kind == "strand" and target not in strands:
                    problem(where, f"{target} is not a section or a strand in the Sections sheet.")
                    continue
                names = [target] if kind == "section" else [n for n, s in self.sections.items() if s["strand"] == target]
                names = [name for name in names if (name, subject) in self.assignments]
                if not names:
                    problem(where, f"{target} does not have {subject}.")
                for name in names:
                    before = by.get((name, subject))
                    if before == kind:
                        problem(where, f"{name} already has a rule for {subject}.")
                    elif before != "section":
                        by[(name, subject)] = kind
                        self.assignments[(name, subject)].update(days=days, days_must=mode == "MUST",
                                                                 periods=[] if len(only) == self.week.period_count else only)

    # --- the sheets against each other --------------------------------------------------------------

    def compare(self):
        """What only shows when the sheets are read together: subjects with no teacher, and loads that can't fit."""
        def problem(where, message):
            self.add(self.errors, where, message)

        given, periods, all_days = {}, self.week.period_count, range(self.week.day_count)
        for name, subject in self.assignments:
            given.setdefault(name, []).append(subject)
        for name, section in self.sections.items():
            have, listed = given.get(name, []), section["subjects"]
            for subject in listed:
                if subject not in have:
                    problem(section["where"], f"{name} takes {subject}, but no teacher has it in the Teaching load sheet.")
            if listed:
                for subject in have:
                    if subject not in listed:
                        problem(self.assignments[(name, subject)]["where"],
                                f"{subject} is not in the subjects of {name} in the Sections sheet.")
            total = sum(self.assignments[(name, subject)]["per_week"] for subject in have)
            if total > self.week.slots:
                problem(section["where"], f"{name} has {total} periods a week but only {self.week.slots} fit.")
        for name, teacher in self.teachers.items():
            mine = [item for item in self.assignments.values() if item["teacher"] == name]
            total, room = sum(item["per_week"] for item in mine), open_periods(teacher, periods, all_days)
            if total > room:
                problem(teacher["where"], f"{name} has {total} periods a week to teach but can only teach {room}.")
            for item in mine:
                only_days = item["days"] if item["days"] and item["days_must"] else None
                if not only_days and not item["periods"]:
                    continue
                room = open_periods(teacher, periods, only_days or all_days, item["periods"])
                if item["per_week"] > room and item["periods"]:
                    problem(item["where"], f"{item['subject']} of {item['section']} needs {item['per_week']} periods, but {name} "
                                           f"can only teach {room} in its days and periods.")
                elif item["per_week"] > room:
                    problem(item["where"], f"{item['subject']} of {item['section']} needs {item['per_week']} periods on its "
                                           f"days, but {name} can only teach {room} then.")
        for item in self.assignments.values():
            days = len(item["days"]) if item["days"] and item["days_must"] else self.week.day_count
            if item["per_day"] and item["per_week"] > item["per_day"] * days:
                problem(item["where"], f"{item['subject']} of {item['section']}: {item['per_week']} sessions a week do not fit "
                                       f"on {days} days with {item['per_day']} a day.")
            size = min(item["per_day"] or 0, item["per_week"])
            if item["periods"] and size > len(item["periods"]):
                problem(item["where"], f"{item['subject']} of {item['section']} needs at least {size} periods in the Section "
                                       f"rules sheet for {item['per_day']} sessions a day.")
        subjects = list(dict.fromkeys(subject for _, subject in self.assignments))
        for names in (list(self.teachers), subjects):
            for index, name in enumerate(names):
                for other in get_close_matches(name, names[:index], n=1, cutoff=SAME_NAME):
                    self.add(self.warnings, ("load", None), f"{other} and {name} look alike. Check if they are the same.")

    def summary(self):
        """What the admin looks over before importing."""
        items = list(self.assignments.values())
        return {
            "sections": [{"name": name, "periods": sum(i["per_week"] for i in items if i["section"] == name),
                          "subjects": [{"subject": i["subject"], "teacher": i["teacher"], "per_week": i["per_week"], "per_day": i["per_day"],
                                        "days": i["days"], "days_must": i["days_must"], "periods": i["periods"]}
                                       for i in items if i["section"] == name]} for name in self.sections],
            "days": self.week.day_names,
            "hours": [self.week.label(period) for period in range(self.week.period_count)],
            "teachers": len(self.teachers),
            "periods": sum(item["per_week"] for item in items),
            "not_linked": [name for name, teacher in self.teachers.items() if teacher["user_id"] is None],
        }
