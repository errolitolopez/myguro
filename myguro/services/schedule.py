import random
from collections import Counter

from myguro.domain.schedule import DEFAULT_RULES, check, check_inputs, days_needed, generate
from myguro.domain.schedule_import import ScheduleFile, tidy
from myguro.domain.schedule_input import clean_whole, clean_assignment, clean_days, clean_periods, clean_section, clean_teacher
from myguro.domain.schedule_week import DAY_NAMES, clean_week, load_week
from myguro.errors import NotFoundError, ValidationError, say
from myguro.repositories import ScheduleRepository
from myguro.services.base import Service

PUBLISHED_KEY = "schedule_published"
MAX_GAP_KEY = "schedule_max_gap"
MAX_PER_DAY_KEY = "schedule_max_per_day"
# A swap that breaks one of these is refused; the other broken rules are only warned about.
HARD_KINDS = ("teacher_double", "teacher_blocked", "too_long_day", "wrong_day", "wrong_period")
NO_GAPS_KEY = "schedule_no_student_gaps"
WEEK_KEY = "schedule_week"

MAX_MOVES = 100  # unsaved moves in the side by side window


def days_of(row):
    """The days in an assignment's row, "0,1,2" -> [0, 1, 2]."""
    return [int(day) for day in row["days"].split(",") if day]


def periods_of(row):
    """The only periods in an assignment's row, "0,1" -> [0, 1]; [] = any."""
    return [int(period) for period in row["periods"].split(",") if period]


class ScheduleService(Service):
    """The schedule generator. Admin: enter the data, build, swap by hand, publish. Teacher: see their own."""

    def __init__(self, db, user=None):
        super().__init__(db, user)
        self.schedule = ScheduleRepository(db)

    # --- the school's rules --------------------------------------------------------------------

    def rules(self):
        """{"max_gap", "max_per_day", "no_student_gaps"} as the admin set them (the defaults until then)."""
        saved_gap = self.settings.get(MAX_GAP_KEY)
        saved_day = self.settings.get(MAX_PER_DAY_KEY)
        return {"max_gap": int(saved_gap) if saved_gap not in (None, "") else DEFAULT_RULES["max_gap"],
                "max_per_day": int(saved_day) if saved_day not in (None, "") else None,
                "no_student_gaps": self.settings.get(NO_GAPS_KEY) != "0"}  # on until the admin turns it off

    def hard_kinds(self):
        """The broken rules that a change by hand may not add."""
        return (*HARD_KINDS, "hole") if self.rules()["no_student_gaps"] else HARD_KINDS

    def set_rules(self, data):
        gap = clean_whole(data.get("max_gap"), "Longest gap", 0, self.week.period_count)
        per_day = clean_whole(data.get("max_per_day"), "Most periods a day", 1, self.week.period_count, required=False)
        no_gaps = data.get("no_student_gaps", self.rules()["no_student_gaps"])
        if not isinstance(no_gaps, bool):
            raise ValidationError("Choose if students may have gaps.")
        self.settings.set(NO_GAPS_KEY, "1" if no_gaps else "0")
        self.settings.set(MAX_GAP_KEY, str(gap))
        self.settings.set(MAX_PER_DAY_KEY, "" if per_day is None else str(per_day))
        self.log("schedule.rules_changed", "settings", "Changed the schedule rules.")
        self.commit()
        return self.rules()

    # --- the school's days and class hours --------------------------------------------------------

    @property
    def week(self):
        """The school's days and periods as the admin set them (the default week until then)."""
        return load_week(self.settings.get(WEEK_KEY))

    def broken(self, slots, assignments, teachers):
        """The rules a timetable breaks (see check)."""
        week = self.week
        return check(slots, assignments, teachers, week.period_count, self.rules(), week.day_count)

    def set_week(self, data):
        """Change the school days and the class hours (see clean_week for the shape). What is on a kept day and period
        moves with it: the timetable, the teachers' limits, and the days and periods of the subjects.
        Refused when a subject would have no day or period left. When classes would leave the timetable nothing is saved
        and the answer is {"saved": False, "lost": how many}, until data["sure"] is true."""
        old = self.week
        week, was = clean_week(data, old.period_count)
        day_to = {place: week.days.index(day) for place, day in enumerate(old.days) if day in week.days}
        period_to = {before: place for place, before in enumerate(was) if before is not None}
        times, stuck = [], []
        for row in self.schedule.assignments():
            days, only = days_of(row), periods_of(row)
            new_days = [day_to[day] for day in days if day in day_to]
            new_only = [period_to[period] for period in only if period in period_to]
            if (days and not new_days) or (only and not new_only):
                stuck.append(f"{self.schedule.section(row['section_id'])['name']} {row['subject']}")
            times.append((row["id"], new_days, row["days_must"], new_only))
        if stuck:  # with an empty list they would be allowed anywhere, which nobody asked for
            names = ", ".join(stuck)
            raise ValidationError(f"Not saved. These subjects are only on days or periods you removed: {names}. "
                                  "Change their days or periods first.")
        slots = self.current_slots()
        kept = [(section, day_to[day], period_to[period], *rest) for section, day, period, *rest in slots
                if day in day_to and period in period_to]
        lost = len(slots) - len(kept)
        if lost and data.get("sure") is not True:
            return {"saved": False, "lost": lost}
        for item in times:
            self.schedule.set_times(*item)
        for teacher_id, blocked in self.schedule.blocked().items():
            self.schedule.set_blocked(teacher_id, [(day_to[day], period_to[period]) for day, period in blocked
                                                   if day in day_to and period in period_to])
        self.schedule.replace_slots(kept)
        if lost:  # the teachers should not see a timetable with classes missing
            self.settings.set(PUBLISHED_KEY, "0")
        self.settings.set(WEEK_KEY, week.dumps())
        self.log("schedule.week_changed", "settings", f"Changed the school days and class hours: {week.day_count} days, "
                 f"{week.period_count} periods a day.")
        self.commit()
        return {"saved": True, "lost": lost}

    # --- reading ---------------------------------------------------------------------------------

    def teacher_json(self, row, blocked):
        return {"id": row["id"], "name": row["name"], "user_id": row["user_id"], "max_gap": row["max_gap"],
                "max_per_day": row["max_per_day"], "blocked": [list(item) for item in blocked.get(row["id"], [])]}

    def engine_input(self):
        """The assignments and teachers in the shapes the generator and the checker take."""
        blocked = self.schedule.blocked()
        assignments = [{"section_id": row["section_id"], "subject": row["subject"], "teacher_id": row["teacher_id"],
                        "per_week": row["per_week"], "days": days_of(row), "days_must": bool(row["days_must"]),
                        "per_day": row["per_day"], "periods": periods_of(row)}
                       for row in self.schedule.assignments()]
        teachers = {row["id"]: {"blocked": set(blocked.get(row["id"], [])), "max_gap": row["max_gap"],
                                "max_per_day": row["max_per_day"]} for row in self.schedule.teachers()}
        return assignments, teachers

    def current_slots(self):
        return [(row["section_id"], row["day"], row["period"], row["subject"], row["teacher_id"])
                for row in self.schedule.slots()]

    def overview(self):
        """Everything the admin's page shows: the data, the rules, and whether a timetable exists."""
        blocked, week = self.schedule.blocked(), self.week
        assignments, teachers = self.engine_input()
        slots = self.current_slots()
        problems = self.broken(slots, assignments, teachers) if slots else []
        names = {row["id"]: row["name"] for row in self.schedule.teachers()}
        return {
            "sections": [{"id": row["id"], "name": row["name"], "grade": row["grade"], "room": row["room"],
                          "adviser": row["adviser"], "strand": row["strand"]} for row in self.schedule.sections()],
            "teachers": [self.teacher_json(row, blocked) for row in self.schedule.teachers()],
            "assignments": [{"id": row["id"], "section_id": row["section_id"], "subject": row["subject"],
                             "teacher_id": row["teacher_id"], "per_week": row["per_week"], "days": days_of(row),
                             "days_must": bool(row["days_must"]), "per_day": row["per_day"], "periods": periods_of(row)}
                            for row in self.schedule.assignments()],
            "accounts": [dict(row) for row in self.schedule.teacher_accounts()],
            "rules": self.rules(),
            "periods": week.periods_json(),
            "days": week.day_names,
            "period_minutes": week.minutes,
            "week": {"all_days": list(DAY_NAMES), "days": list(week.days), "times": [list(pair) for pair in week.times]},
            "built": bool(slots),
            "published": self.settings.get(PUBLISHED_KEY) == "1",
            "problems": [self.describe(problem, names) for problem in problems],
            "missing": self.missing(assignments, slots) if slots else [],
        }

    @staticmethod
    def missing(assignments, slots):
        """The subjects with fewer periods in the timetable than they need: [{section_id, subject, teacher_id, count}]."""
        placed = Counter((slot[0], slot[3]) for slot in slots)
        return [{"section_id": item["section_id"], "subject": item["subject"], "teacher_id": item["teacher_id"], "count": count}
                for item in assignments if (count := item["per_week"] - placed[(item["section_id"], item["subject"])]) > 0]

    def describe(self, problem, names):
        """A problem for the admin to read, with the section's or teacher's name and the day when it has them."""
        text = say(problem["message"])  # in the admin's language
        section = self.schedule.section(problem["section_id"]) if "section_id" in problem else None
        if section:
            text = f"{section['name']}: {text}"
        if problem.get("teacher_id") in names:
            text = f"{names[problem['teacher_id']]}: {text}"
        if "day" in problem:
            text += f" ({self.week.day_names[problem['day']]})"
        return text

    # --- editing the data ---------------------------------------------------------------------

    def add_section(self, data):
        fields = clean_section(data)
        if self.schedule.section_by_name(fields[0]):
            raise ValidationError("There is already a section with this name.")
        section_id = self.schedule.add_section(*fields)
        self.set_loads(data, section_id=section_id)
        self.log("schedule.section_added", "settings", f"Added the schedule section {fields[0]}.",
                 ("schedule_section", section_id, fields[0]))
        self.commit()
        return section_id

    def update_section(self, section_id, data):
        self.require_section(section_id)
        fields = clean_section(data)
        same = self.schedule.section_by_name(fields[0])
        if same and same["id"] != section_id:
            raise ValidationError("There is already a section with this name.")
        self.schedule.update_section(section_id, *fields)
        self.set_loads(data, section_id=section_id)
        self.log("schedule.section_changed", "settings", f"Changed the schedule section {fields[0]}.",
                 ("schedule_section", section_id, fields[0]))
        self.commit()

    def delete_section(self, section_id):
        row = self.require_section(section_id)
        self.schedule.delete_section(section_id)
        self.log("schedule.section_deleted", "settings", f"Deleted the schedule section {row['name']}.",
                 ("schedule_section", section_id, row["name"]))
        self.commit()

    def require_section(self, section_id):
        row = self.schedule.section(section_id)
        if row is None:
            raise NotFoundError("Section not found.")
        return row

    def require_teacher(self, teacher_id):
        row = self.schedule.teacher(teacher_id)
        if row is None:
            raise NotFoundError("Teacher not found.")
        return row

    def check_account(self, user_id, teacher_id=None):
        """The account (if any) must be a teacher account used by no other schedule teacher."""
        if user_id is None:
            return
        if user_id not in {row["id"] for row in self.schedule.teacher_accounts()}:
            raise ValidationError("Choose one of the teacher accounts.")
        if self.schedule.user_taken(user_id, teacher_id):
            raise ValidationError("That account is already linked to another teacher.")

    def add_teacher(self, data):
        name, user_id, max_gap, max_per_day, blocked = clean_teacher(data, self.week)
        self.check_account(user_id)
        teacher_id = self.schedule.add_teacher(name, user_id, max_gap, max_per_day)
        self.schedule.set_blocked(teacher_id, blocked)
        self.set_loads(data, teacher_id=teacher_id)
        # The name is a person's name, so the log only says that a teacher was added
        self.log("schedule.teacher_added", "settings", "Added a schedule teacher.", ("schedule_teacher", teacher_id, ""))
        self.commit()
        return teacher_id

    def update_teacher(self, teacher_id, data):
        self.require_teacher(teacher_id)
        name, user_id, max_gap, max_per_day, blocked = clean_teacher(data, self.week)
        self.check_account(user_id, teacher_id)
        self.schedule.update_teacher(teacher_id, name, user_id, max_gap, max_per_day)
        self.schedule.set_blocked(teacher_id, blocked)
        self.set_loads(data, teacher_id=teacher_id)
        self.log("schedule.teacher_changed", "settings", "Changed a schedule teacher.", ("schedule_teacher", teacher_id, ""))
        self.commit()

    def set_loads(self, data, teacher_id=None, section_id=None):
        """Make the subjects of a teacher or of a section exactly data["loads"], a list of {section_id, subject,
        teacher_id, per_week} (the id given here is filled in); no "loads" = leave them.
        For a teacher, a subject that another teacher has is refused, unless its "take" is true: then it moves.
        The caller commits, so the teacher or section and all the subjects are saved together or not at all."""
        if "loads" not in data:
            return
        loads = data["loads"]
        if not isinstance(loads, list) or not all(isinstance(item, dict) for item in loads):
            raise ValidationError("Choose the subjects again.")
        owner = {"section_id": section_id} if teacher_id is None else {"teacher_id": teacher_id}
        wanted = {}
        for item in loads:
            section, subject, teacher, per_week, _ = clean_assignment({**item, **owner, "per_day": None}, self.week)
            name = self.require_section(section)["name"]
            if (section, subject) in wanted:
                raise ValidationError(f"{name} has {subject} twice in the list.")
            before = self.schedule.assignment_of(section, subject)
            if teacher_id is not None and before and before["teacher_id"] != teacher_id and item.get("take") is not True:
                raise ValidationError(f"{name} already has {subject} with another teacher.")
            wanted[(section, subject)] = (teacher, per_week)
        for row in self.schedule.assignments():
            mine = row["section_id"] == section_id if teacher_id is None else row["teacher_id"] == teacher_id
            if mine and (row["section_id"], row["subject"]) not in wanted:
                self.remove_assignment(row)
        for (section, subject), (teacher, per_week) in wanted.items():
            before = self.schedule.assignment_of(section, subject)
            if not before or (before["teacher_id"], before["per_week"]) != (teacher, per_week):
                self.save_assignment({"section_id": section, "subject": subject, "teacher_id": teacher, "per_week": per_week})

    def delete_teacher(self, teacher_id):
        self.require_teacher(teacher_id)
        if self.schedule.teacher_in_use(teacher_id):
            raise ValidationError("This teacher still has subjects. Remove or change those first.")
        self.schedule.delete_teacher(teacher_id)
        self.log("schedule.teacher_deleted", "settings", "Deleted a schedule teacher.", ("schedule_teacher", teacher_id, ""))
        self.commit()

    def set_assignment(self, data):
        assignment_id = self.save_assignment(data)
        self.commit()
        return assignment_id

    def save_assignment(self, data):
        """Add a subject to a section or change it, without the commit. Without "days", "periods" or "per_day" in data,
        the ones it has now are kept. Returns the id."""
        section_id, subject, teacher_id, per_week, per_day = clean_assignment(data, self.week)
        section = self.require_section(section_id)
        self.require_teacher(teacher_id)
        before = self.schedule.assignment_of(section_id, subject)
        if "per_day" not in data and before:
            per_day = before["per_day"]
        if "days" in data:
            chosen, must = clean_days(data, self.week)
        else:
            chosen, must = (days_of(before), bool(before["days_must"])) if before else ([], True)
        only = clean_periods(data, self.week) if "periods" in data else periods_of(before) if before else []
        days, day_size = len(chosen) if chosen and must else self.week.day_count, len(only) or self.week.period_count
        if per_day and per_week > per_day * days:
            raise ValidationError(f"Not saved. {per_week} a week with {per_day} a day needs {days_needed(per_week, per_day)} days, "
                                  f"but only {days} can be used. Choose a bigger number in A day, or more days.")
        if per_week > days * day_size:
            raise ValidationError(f"{per_week} periods a week do not fit in the days and periods you chose.")
        if per_day and min(per_day, per_week) > day_size:
            raise ValidationError(f"Choose at least {min(per_day, per_week)} periods for {per_day} sessions a day.")
        assignment_id = self.schedule.set_assignment(section_id, subject, teacher_id, per_week, per_day)
        self.schedule.set_times(assignment_id, chosen, must, only)
        # Its periods in the built timetable no longer match: they are dropped, so Generate refills them. When only the
        # days, the periods or the sessions a day changed they stay, and the page says what to move (or to build again)
        if not before or (before["teacher_id"], before["per_week"]) != (teacher_id, per_week):
            self.schedule.delete_slots_of(section_id, subject)
        self.log("schedule.assignment_set", "settings", f"Set {subject} for {section['name']}: {per_week} periods a week.",
                 ("schedule_section", section_id, section["name"]))
        return assignment_id

    def delete_assignment(self, assignment_id):
        row = self.schedule.assignment(assignment_id)
        if row is None:
            raise NotFoundError("Subject not found.")
        self.remove_assignment(row)
        self.commit()

    def remove_assignment(self, row):
        """Delete a subject of a section and its periods in the timetable, without the commit."""
        self.schedule.delete_slots_of(row["section_id"], row["subject"])
        self.schedule.delete_assignment(row["id"])
        self.log("schedule.assignment_deleted", "settings", f"Removed {row['subject']} from a schedule section.")

    # --- the Excel file ------------------------------------------------------------------------------

    def import_file(self, rows, titles, dry_run):
        """Replace all the schedule data with an Excel file's (rows from read_schedule_file) and build the timetable.
        dry_run only checks it. Any error: nothing is saved. Returns {"errors", "warnings", "summary", "built"}."""
        accounts = {row["username"].lower(): row["id"] for row in self.schedule.teacher_accounts()}
        file = ScheduleFile(rows, titles, accounts, self.week)
        self.keep_links(file.teachers, set(accounts.values()))
        answer = {"errors": file.errors, "warnings": file.warnings, "summary": None, "built": None}
        if file.errors:
            return answer
        answer["summary"] = file.summary()
        if dry_run:
            return answer
        self.schedule.clear()
        self.settings.set(WEEK_KEY, file.week.dumps())
        section_ids, teacher_ids = {}, {}
        for name, item in file.sections.items():
            section_ids[name] = self.schedule.add_section(name, item["grade"], item["room"], item["adviser"])
            self.schedule.set_strand(section_ids[name], item["strand"])
        for name, item in file.teachers.items():
            teacher_ids[name] = self.schedule.add_teacher(name, item["user_id"], item["max_gap"], item["max_per_day"])
            self.schedule.set_blocked(teacher_ids[name], sorted(item["blocked"]))
        for item in file.assignments.values():
            assignment_id = self.schedule.set_assignment(section_ids[item["section"]], item["subject"],
                                                         teacher_ids[item["teacher"]], item["per_week"], item["per_day"])
            self.schedule.set_times(assignment_id, item["days"], item["days_must"], item["periods"])
        self.log("schedule.imported", "settings", f"Imported the schedule from Excel: {len(section_ids)} sections, "
                 f"{len(teacher_ids)} teachers.")
        try:
            answer["built"] = self.generate()  # commits, so the data and its timetable are saved together
        except ValidationError as error:  # no timetable without gaps: keep the data, so the admin can change it
            self.settings.set(PUBLISHED_KEY, "0")
            self.commit()
            answer["built"] = {"placed": 0, "unplaced": [], "problems": [say(error.message)]}
        return answer

    def keep_links(self, teachers, active):
        """A teacher with no username in the file keeps the account linked to the same name now."""
        used = {item["user_id"] for item in teachers.values()}
        for row in self.schedule.teachers():
            item = teachers.get(tidy(row["name"]))
            if item and item["user_id"] is None and row["user_id"] in active and row["user_id"] not in used:
                item["user_id"] = row["user_id"]
                used.add(row["user_id"])

    def export_rows(self):
        """The current sections, teachers and subjects as the rows of the Excel file (see schedule_excel.SHEETS)."""
        sections = {row["id"]: row for row in self.schedule.sections()}
        teachers = {row["id"]: row for row in self.schedule.teachers()}
        usernames = {row["id"]: row["username"] for row in self.schedule.teacher_accounts()}
        blocked = self.schedule.blocked()
        subjects, load, rules, week = {}, {}, {}, self.week
        for row in self.schedule.assignments():
            section, days, only = sections[row["section_id"]], tuple(days_of(row)), tuple(periods_of(row))
            subjects.setdefault(section["id"], []).append(row["subject"])
            key = (teachers[row["teacher_id"]]["name"], row["subject"], section["grade"], row["per_week"],
                   row["per_day"] or 0)  # 0 = none: the rows are sorted, and None can not be compared
            load.setdefault(key, []).append(section["name"])
            if days or only:
                rules.setdefault((row["subject"], days, row["days_must"], only), []).append(section["name"])
        limits = []
        for row in teachers.values():
            days = {}
            for day, period in blocked.get(row["id"], []):
                days.setdefault(f"day{week.days[day]}", []).append(str(period + 1))
            if days or row["max_per_day"] is not None or row["max_gap"] is not None or row["user_id"] in usernames:
                limits.append({"teacher": row["name"], "max_per_day": row["max_per_day"], "max_gap": row["max_gap"],
                               "username": usernames.get(row["user_id"]),
                               **{day: "All" if len(periods) == week.period_count else ", ".join(periods)
                                  for day, periods in days.items()}})
        return {
            "load": [{"teacher": teacher, "subject": subject, "grade": grade, "count": len(names), "per_week": per_week,
                      "minutes": week.minutes, "sections": ", ".join(names), "per_day": per_day or None}
                     for (teacher, subject, grade, per_week, per_day), names in sorted(load.items())]
                    # A teacher with no subjects is a name alone, so an import keeps them and their limits
                    + [{"teacher": row["name"]} for row in teachers.values() if row["name"] not in {key[0] for key in load}],
            "sections": [{"section": row["name"], "grade": row["grade"], "strand": row["strand"], "room": row["room"],
                          "adviser": row["adviser"], "subjects": ", ".join(subjects.get(row["id"], []))}
                         for row in sections.values()],
            "limits": limits,
            "rules": [{"target": ", ".join(names), "subject": subject, "days": ", ".join(week.day_names[day][:3] for day in days),
                       "mode": "Must" if must else "Prefer",
                       "periods": ", ".join(str(period + 1) for period in only)} for (subject, days, must, only), names in rules.items()],
        }

    # --- building and changing the timetable ------------------------------------------------------

    def generate(self, data=None):
        """Build a new timetable from the data and the rules, replacing the old one (it becomes unpublished).
        Refused, with the old one kept, when the data can not fit (a teacher with too many periods, ...), or when
        students may have no gaps and none without gaps is found.
        Returns the lessons that could not be placed and any problem with the data."""
        assignments, teachers = self.engine_input()
        if not assignments:
            raise ValidationError("Add the sections, teachers and their subjects first.")
        names, week = {row["id"]: row["name"] for row in self.schedule.teachers()}, self.week
        impossible = check_inputs(assignments, teachers, week.period_count, week.day_count)
        if impossible:  # no search can fix these, and a timetable with lessons missing only confuses
            reasons = " ".join(self.describe(problem, names) for problem in impossible)
            raise ValidationError(f"The schedule can not be built, so nothing was changed. {reasons}")
        seed = (data or {}).get("seed")
        if seed is None:
            seed = random.randrange(1, 10**6)
        result = generate(assignments, teachers, week.period_count, self.rules(), seed=seed, days=week.day_count)
        if self.rules()["no_student_gaps"] and result["gaps"]:
            where = ", ".join(sorted({self.schedule.section(section_id)["name"] for section_id, _ in result["gaps"]}))
            raise ValidationError(f"No timetable without gaps was found, so nothing was changed. Still with a gap: {where}. "
                                  "Build again, or loosen the days, periods or teacher limits.")
        self.schedule.replace_slots(result["slots"])
        self.settings.set(PUBLISHED_KEY, "0")
        sections = {row["id"]: row["name"] for row in self.schedule.sections()}
        self.log("schedule.generated", "settings", f"Built the schedule: {len(result['slots'])} periods placed, "
                 f"{len(result['unplaced'])} not placed.")
        self.commit()
        return {
            "placed": len(result["slots"]),
            "unplaced": [f"{sections.get(item['section_id'], '?')}: {item['subject']} ({names.get(item['teacher_id'], '?')})"
                         for item in result["unplaced"]],
            "problems": [],
        }

    def swap(self, data):
        """Swap what two periods of one section hold, as {section_id, a: [day, period], b: [day, period]}. A free
        period can be swapped with a lesson (it moves there). Refused when a teacher would be in two places, in a
        period they cannot teach, or over their limit a day, or a subject on a day or in a period it is not allowed in; other broken rules come back as warnings."""
        section = self.require_section(data.get("section_id"))
        cells = []
        for key in ("a", "b"):
            cell = data.get(key)
            if not (isinstance(cell, (list, tuple)) and len(cell) == 2):
                raise ValidationError("Choose two periods.")
            cells.append((clean_whole(cell[0], "Day", 0, self.week.day_count - 1), clean_whole(cell[1], "Period", 0, self.week.period_count - 1)))
        if cells[0] == cells[1]:
            raise ValidationError("Choose two different periods.")
        slots = self.current_slots()
        mine = {(slot[1], slot[2]): slot for slot in slots if slot[0] == section["id"]}
        first, second = mine.get(cells[0]), mine.get(cells[1])
        if first is None and second is None:
            raise ValidationError("Both periods are free.")
        others = [slot for slot in slots if slot not in (first, second)]
        moved = []
        if first is not None:
            moved.append((section["id"], *cells[1], first[3], first[4]))
        if second is not None:
            moved.append((section["id"], *cells[0], second[3], second[4]))
        assignments, teachers = self.engine_input()
        names = {row["id"]: row["name"] for row in self.schedule.teachers()}
        before = self.broken(slots, assignments, teachers)
        after = self.broken(others + moved, assignments, teachers)
        known = {self.problem_key(problem) for problem in before}
        new = [problem for problem in after if self.problem_key(problem) not in known]
        refused = [problem for problem in new if problem["kind"] in self.hard_kinds()]
        if refused:
            raise ValidationError(self.describe(refused[0], names))
        self.schedule.replace_slots(others + moved)
        self.log("schedule.swapped", "settings", f"Swapped two periods of {section['name']}.",
                 ("schedule_section", section["id"], section["name"]))
        self.commit()
        return {"warnings": [self.describe(problem, names) for problem in new]}

    def place(self, data):
        """Put one period of a subject that is not in the timetable yet in a free period of its section, as {section_id,
        subject, day, period}. Refused for the same reasons as a swap; other broken rules come back as warnings."""
        section = self.require_section(data.get("section_id"))
        slots = self.current_slots()
        assignments, teachers = self.engine_input()
        after = self.with_placed(slots, assignments, {**data, "place": data})
        names = {row["id"]: row["name"] for row in self.schedule.teachers()}
        known = {self.problem_key(problem) for problem in self.broken(slots, assignments, teachers)}
        new = [problem for problem in self.broken(after, assignments, teachers)
               if self.problem_key(problem) not in known]
        refused = [problem for problem in new if problem["kind"] in self.hard_kinds()]
        if refused:
            raise ValidationError(self.describe(refused[0], names))
        self.schedule.replace_slots(after)
        self.log("schedule.placed", "settings", f"Placed {after[-1][3]} of {section['name']} by hand.",
                 ("schedule_section", section["id"], section["name"]))
        self.commit()
        return {"warnings": [self.describe(problem, names) for problem in new]}

    # --- trading times between two timetables ---------------------------------------------------------

    def trade(self, data):
        """Try a list of moves on the saved timetable, and save them when data["save"] is true.

        moves: [{"a": {"view", "day", "period"}, "b": {...}}] in the order they were made; a view is "s:<section id>" or
        "t:<teacher id>". The class in each tapped cell goes to the other cell's time. When its section already has a
        class then, the two trade places. A free cell only gives its time.
        A move can also be {"place": {"section_id", "subject"}, "day", "period"}: a period that is not in the timetable
        yet goes to that time, which must be free in its section.
        views: the timetables to send back. Returns {"grids", "missing", "problems", "warnings", "saved"}: problems (a teacher in
        two places, ...) stop the save, so a few moves can pass through a clash on the way to a good timetable."""
        moves, views = data.get("moves"), data.get("views") or []
        if not isinstance(moves, list) or len(moves) > MAX_MOVES or not isinstance(views, list) or len(views) > 2:
            raise ValidationError("Choose the periods again.")
        saved = self.current_slots()
        slots = saved
        assignments, teachers = self.engine_input()
        for move in moves:
            placing = isinstance(move, dict) and "place" in move
            slots = self.with_placed(slots, assignments, move) if placing else self.moved(slots, move)
        names = {row["id"]: row["name"] for row in self.schedule.teachers()}
        known = {self.problem_key(p) for p in self.broken(saved, assignments, teachers)}
        new = [p for p in self.broken(slots, assignments, teachers)
               if self.problem_key(p) not in known]
        hard = [p for p in new if p["kind"] in self.hard_kinds()]
        save = data.get("save") is True
        if save:
            if hard:
                raise ValidationError(self.describe(hard[0], names))
            if not moves:
                raise ValidationError("There is nothing to save.")
            self.schedule.replace_slots(slots)
            self.log("schedule.traded", "settings", f"Moved classes in the schedule by hand ({len(moves)} changes).")
            self.commit()
            saved = slots
        clashes = {(p.get("teacher_id"), p["day"], p["period"]) for p in hard if "period" in p}
        return {"grids": [self.draft_grid(view, slots, saved, clashes) for view in views], "saved": save,
                "missing": self.missing(assignments, slots),
                "problems": [self.describe(p, names) for p in hard],
                "warnings": [self.describe(p, names) for p in new if p["kind"] not in self.hard_kinds()]}

    def view_slots(self, view, slots):
        """{(day, period): slot} of a timetable, "s:3" (a section) or "t:5" (a teacher)."""
        kind, _, number = view.partition(":") if isinstance(view, str) else ("", "", "")
        if kind not in ("s", "t") or not number.isdecimal():
            raise ValidationError("Choose a section or a teacher.")
        (self.require_section if kind == "s" else self.require_teacher)(int(number))
        return {(slot[1], slot[2]): slot for slot in slots if slot[0 if kind == "s" else 4] == int(number)}

    def moved(self, slots, move):
        """The slots after one move of trade()."""
        times, sections = [], set()
        for key in ("a", "b"):
            cell = move.get(key) if isinstance(move, dict) else None
            if not isinstance(cell, dict):
                raise ValidationError("Choose two periods.")
            time = (clean_whole(cell.get("day"), "Day", 0, self.week.day_count - 1),
                    clean_whole(cell.get("period"), "Period", 0, self.week.period_count - 1))
            slot = self.view_slots(cell.get("view"), slots).get(time)
            times.append(time)
            if slot:
                sections.add(slot[0])
        if times[0] == times[1]:
            raise ValidationError("Both are at the same time. Choose two different times.")
        if not sections:
            raise ValidationError("Both periods are free.")
        other = {times[0]: times[1], times[1]: times[0]}
        return [(slot[0], *other[(slot[1], slot[2])], *slot[3:]) if slot[0] in sections and (slot[1], slot[2]) in other
                else slot for slot in slots]

    def with_placed(self, slots, assignments, move):
        """The slots with one more period of a subject that is not fully in them. Shared by place() and trade()."""
        wanted = move["place"] if isinstance(move["place"], dict) else {}
        section = self.require_section(wanted.get("section_id"))
        time = (clean_whole(move.get("day"), "Day", 0, self.week.day_count - 1),
                clean_whole(move.get("period"), "Period", 0, self.week.period_count - 1))
        item = next((item for item in self.missing(assignments, slots)
                     if item["section_id"] == section["id"] and item["subject"] == wanted.get("subject")), None)
        if item is None:
            raise ValidationError("All the periods of this subject are already in the timetable.")
        if any(slot[:3] == (section["id"], *time) for slot in slots):
            raise ValidationError(f"{section['name']} already has a class then. Choose a free period.")
        return [*slots, (section["id"], *time, item["subject"], item["teacher_id"])]

    def draft_grid(self, view, slots, saved, clashes):
        """A timetable of the unsaved slots; each cell says if it changed and if it clashes. A changed free cell is
        in "emptied" ([day, period])."""
        now, before = self.view_slots(view, slots), self.view_slots(view, saved)
        rows = [dict(zip(("section_id", "day", "period", "subject", "teacher_id"), slot)) for slot in slots]
        owner = int(view[2:])
        grid = self.section_grid(owner, rows) if view[0] == "s" else self.teacher_grid(owner, rows)
        for (day, period), slot in now.items():
            grid["rows"][period][day].update(changed=before.get((day, period)) != slot, clash=(slot[4], day, period) in clashes)
        return {**grid, "emptied": [list(time) for time in before if time not in now]}

    @staticmethod
    def problem_key(problem):
        return (problem["kind"], problem.get("teacher_id"), problem.get("section_id"), problem.get("day"),
                problem.get("period"), problem.get("subject"))

    def set_published(self, data):
        published = data.get("published")
        if not isinstance(published, bool):
            raise ValidationError("Choose publish or unpublish.")
        if published and not self.schedule.slots():
            raise ValidationError("Build the schedule first.")
        self.settings.set(PUBLISHED_KEY, "1" if published else "0")
        self.log("schedule.published" if published else "schedule.unpublished", "settings",
                 "Published the schedule to the teachers." if published else "Took the schedule back from the teachers.")
        self.commit()
        return published

    # --- the weekly grids -------------------------------------------------------------------------

    def grid(self, cells):
        """{"periods", "days", "rows": [[cell or None per day] per period]} from {(day, period): cell}."""
        week = self.week
        return {"periods": week.periods_json(), "days": week.day_names,
                "rows": [[cells.get((day, period)) for day in range(week.day_count)] for period in range(week.period_count)]}

    def section_grid(self, section_id, slots=None):
        """The week of a section, from the saved timetable or from these slots (rows of schedule_slots)."""
        section = self.require_section(section_id)
        names = {row["id"]: row["name"] for row in self.schedule.teachers()}
        cells = {(row["day"], row["period"]): {"subject": row["subject"], "teacher": names.get(row["teacher_id"], "")}
                 for row in (self.schedule.slots() if slots is None else slots) if row["section_id"] == section_id}
        return {"title": section["name"], "details": " · ".join(filter(None, [section["room"] and f"Room {section['room']}",
                                                                              section["adviser"]])), **self.grid(cells)}

    def teacher_cells(self, teacher_id, slots=None):
        sections = {row["id"]: row for row in self.schedule.sections()}
        return {(row["day"], row["period"]): {"subject": row["subject"], "section": sections[row["section_id"]]["name"],
                                              "room": sections[row["section_id"]]["room"]}
                for row in (self.schedule.slots() if slots is None else slots) if row["teacher_id"] == teacher_id}

    def teacher_grid(self, teacher_id, slots=None):
        teacher = self.require_teacher(teacher_id)
        cells = self.teacher_cells(teacher_id, slots)
        return {"title": teacher["name"], "details": plural_periods(len(cells)), **self.grid(cells)}

    def all_grids(self, by):
        """The grid of every section (by="sections") or teacher (by="teachers"), each with its id."""
        if by == "sections":
            return [{"id": row["id"], **self.section_grid(row["id"])} for row in self.schedule.sections()]
        if by == "teachers":
            return [{"id": row["id"], **self.teacher_grid(row["id"])} for row in self.schedule.teachers()]
        raise NotFoundError("Not found.")

    def my_schedule(self):
        """A teacher's own weekly grid, once the admin published it (None-like answer before that)."""
        teacher = self.schedule.teacher_for_user(self.user["id"])
        if teacher is None or self.settings.get(PUBLISHED_KEY) != "1":
            return {"available": False}
        cells = self.teacher_cells(teacher["id"])
        return {"available": True, "title": "My schedule", "details": plural_periods(len(cells)), **self.grid(cells)}


def plural_periods(count):
    return f"{count} period{'' if count == 1 else 's'} a week"
