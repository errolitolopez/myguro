"""Building a weekly timetable: the rules, the search, and a checker that lists broken rules.

No Flask and no SQL: it gets plain lists and dicts and returns plain lists and dicts.

A slot is (section_id, day, period, subject, teacher_id); days are 0 = Monday ... 4 = Friday and periods are
0, 1, 2 ... in the order of the school day (the health break is not a period).
"""

import math
import random

DAYS = 5
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
# The teaching periods of a school day. The health break after the third one is not a period.
PERIOD_TIMES = (("6:00", "6:50"), ("6:50", "7:40"), ("7:40", "8:30"), ("8:45", "9:35"), ("9:35", "10:25"),
                ("10:25", "11:15"))
BREAK_AFTER = 2  # the index of the period the health break follows

# What the generator is told when the admin has not changed anything.
DEFAULT_RULES = {
    "max_gap": 2,           # longest idle stretch (in periods) a teacher may have between two classes of a day
    "max_per_day": None,    # most periods a teacher teaches in a day; None = every period of the day
    "no_student_gaps": False,  # True: a section must have no free period between two lessons
    "max_subject_per_day": 2,  # most periods of one subject a section has in a day (more for a long subject)
}

# How much each avoided thing costs. A smaller total is a better timetable.
LONG_GAP_PENALTY = 1000   # per idle period beyond max_gap
GAP_PENALTY = 10          # per idle period between a teacher's classes
HOLE_PENALTY = 60         # per free period in a section's day that has a lesson after it
STRICT_HOLE_PENALTY = 1000  # the same between two lessons, when no_student_gaps is on
STRICT_TRIES = 20         # most tries to find a timetable without gaps, when no_student_gaps is on
TOO_MANY_PENALTY = 500    # per period over max_subject_per_day
SPLIT_PENALTY = 40        # per break in a subject's periods of one day (they should be back to back)
OFF_DAY_PENALTY = 200     # per period of a subject outside the days it prefers
SPREAD_PENALTY = 25       # per day a subject could use but does not
EXTRA_DAY_PENALTY = 1500  # per day over the days a subject with its own sessions a day needs


def days_needed(per_week, per_day):
    """days_needed(2, 2) -> 1, days_needed(5, 2) -> 3: the days a subject meets on."""
    return math.ceil(per_week / per_day)


def open_periods(teacher, periods, days=range(DAYS), only=()):
    """How many periods on these days (of these periods only, when given) the teacher ({"blocked": ...}) can teach."""
    blocked = teacher.get("blocked", ())
    return sum(1 for day in days for period in (only or range(periods)) if (day, period) not in blocked)


def check_inputs(assignments, teachers, periods):
    """Problems that make a timetable impossible whatever the search does (a list of sentences)."""
    problems = []
    per_section, per_teacher = {}, {}
    for item in assignments:
        only_days = item["days"] if item.get("days") and item.get("days_must", True) else None
        if only_days or item.get("periods"):
            open_slots = open_periods(teachers.get(item["teacher_id"], {}), periods, only_days or range(DAYS), item.get("periods"))
            if item["per_week"] > open_slots:
                problems.append({"kind": "days_full", "section_id": item["section_id"], "subject": item["subject"],
                                 "teacher_id": item["teacher_id"],
                                 "message": f"{item['subject']} needs {item['per_week']} periods on its days but only "
                                            f"{open_slots} are open." if not item.get("periods") else
                                            f"{item['subject']} needs {item['per_week']} periods, but only {open_slots} of the "
                                            "days and periods chosen for it are open."})
    for item in assignments:
        per_section[item["section_id"]] = per_section.get(item["section_id"], 0) + item["per_week"]
        per_teacher[item["teacher_id"]] = per_teacher.get(item["teacher_id"], 0) + item["per_week"]
    for section_id, total in per_section.items():
        if total > DAYS * periods:
            problems.append({"kind": "section_full", "section_id": section_id,
                             "message": f"A section has {total} periods a week but only {DAYS * periods} fit."})
    for teacher_id, total in per_teacher.items():
        info = teachers.get(teacher_id, {})
        room = DAYS * periods - len(info.get("blocked", ()))
        if total > room:
            problems.append({"kind": "teacher_full", "teacher_id": teacher_id,
                             "message": f"A teacher has {total} periods a week to teach but only {room} are open."})
    return problems


class Timetable:
    """The working state of one search: who is where, and what it costs."""

    def __init__(self, assignments, teachers, periods, rules):
        self.periods = periods
        self.rules = {**DEFAULT_RULES, **(rules or {})}
        self.teachers = teachers
        self.lessons = []  # (section_id, subject, teacher_id), one per period to place
        self.per_week = {}  # (section_id, subject) -> periods a week
        self.must_days = {}  # (section_id, subject) -> the only days it may be on
        self.prefer_days = {}  # (section_id, subject) -> the days it should be on first
        self.only_periods = {}  # (section_id, subject) -> the only periods of a day it may be in
        self.per_day = {}  # (section_id, subject) -> its sessions on each day it meets, when the admin chose that
        for item in assignments:
            for _ in range(item["per_week"]):
                self.lessons.append((item["section_id"], item["subject"], item["teacher_id"]))
            key = (item["section_id"], item["subject"])
            self.per_week[key] = self.per_week.get(key, 0) + item["per_week"]
            if item.get("days"):
                (self.must_days if item.get("days_must", True) else self.prefer_days)[key] = frozenset(item["days"])
            if item.get("periods"):
                self.only_periods[key] = frozenset(item["periods"])
            if item.get("per_day"):
                self.per_day[key] = item["per_day"]
        self.block_sizes = {}  # section -> the sessions a day (over 1) of its subjects: improve() moves those together
        for (section, _), size in self.per_day.items():
            if size > 1:
                self.block_sizes.setdefault(section, []).append(size)
        self.sections = sorted({lesson[0] for lesson in self.lessons})
        # grid[section][day][period] = lesson number or None
        self.grid = {s: [[None] * periods for _ in range(DAYS)] for s in self.sections}
        self.occupied = {}  # (teacher, day, period) -> how many sections the teacher is in (must stay <= 1)
        self.teacher_load = {}  # (teacher, day) -> periods taught that day

    # --- limits -------------------------------------------------------------------------------

    def max_per_day(self, teacher):
        own = self.teachers.get(teacher, {}).get("max_per_day")
        return own or self.rules["max_per_day"] or self.periods

    def max_gap(self, teacher):
        own = self.teachers.get(teacher, {}).get("max_gap")
        return self.rules["max_gap"] if own is None else own

    def blocked(self, teacher, day, period):
        return (day, period) in self.teachers.get(teacher, {}).get("blocked", ())

    def teacher_free(self, teacher, day, period):
        return not self.occupied.get((teacher, day, period)) and not self.blocked(teacher, day, period)

    def day_allowed(self, section, subject, day):
        days = self.must_days.get((section, subject))
        return days is None or day in days

    def period_allowed(self, section, subject, period):
        only = self.only_periods.get((section, subject))
        return only is None or period in only

    def subject_limit(self, section, subject):
        """Most periods of the subject in one day: its own sessions a day, or the rule, or more when the week's
        periods can not fit otherwise (18 a week is 4 a day; 18 a week on three days is 6 a day)."""
        key = (section, subject)
        if key in self.per_day:
            return min(self.periods, self.per_day[key])
        days = len(self.must_days.get(key) or self.prefer_days.get(key) or range(DAYS))
        needed = math.ceil(self.per_week.get(key, 0) / days)
        return min(self.periods, max(self.rules["max_subject_per_day"], needed))

    # --- changing the state ---------------------------------------------------------------------

    def put(self, lesson, day, period):
        section, _, teacher = self.lessons[lesson]
        self.grid[section][day][period] = lesson
        self.occupied[(teacher, day, period)] = self.occupied.get((teacher, day, period), 0) + 1
        self.teacher_load[(teacher, day)] = self.teacher_load.get((teacher, day), 0) + 1

    def take(self, lesson, day, period):
        section, _, teacher = self.lessons[lesson]
        self.grid[section][day][period] = None
        self.occupied[(teacher, day, period)] -= 1
        self.teacher_load[(teacher, day)] -= 1

    # --- costs (each one looks at a single teacher-day, section-day or section-subject) ---------------

    def teacher_day_cost(self, teacher, day):
        taught = [p for p in range(self.periods) if self.occupied.get((teacher, day, p))]
        if len(taught) < 2:
            return 0
        cost, longest, run = 0, 0, 0
        for before, after in zip(taught, taught[1:]):
            run = after - before - 1
            longest = max(longest, run)
            cost += run * GAP_PENALTY
        return cost + max(0, longest - self.max_gap(teacher)) * LONG_GAP_PENALTY

    def section_day_cost(self, section, day):
        row = self.grid[section][day]
        cost, free, counts, where = 0, 0, {}, {}
        for period, lesson in enumerate(row):
            if lesson is None:
                free += 1
                continue
            # Every free period before this lesson is a hole; before the first lesson it is only a late start
            cost += free * (STRICT_HOLE_PENALTY if where and self.rules["no_student_gaps"] else HOLE_PENALTY)
            free = 0
            subject = self.lessons[lesson][1]
            counts[subject] = counts.get(subject, 0) + 1
            where.setdefault(subject, []).append(period)
        for subject, count in counts.items():
            limit = self.subject_limit(section, subject)
            if count > limit:
                cost += (count - limit) * TOO_MANY_PENALTY
            else:
                cost += SPLIT_PENALTY * sum(1 for a, b in zip(where[subject], where[subject][1:]) if b - a != 1)
            preferred = self.prefer_days.get((section, subject))
            if preferred is not None and day not in preferred:
                cost += count * OFF_DAY_PENALTY
        return cost

    def section_subject_cost(self, section, subject):
        days = sum(1 for day in range(DAYS)
                   if any(lesson is not None and self.lessons[lesson][1] == subject for lesson in self.grid[section][day]))
        key = (section, subject)
        if key in self.per_day:
            return max(0, days - days_needed(self.per_week[key], self.per_day[key])) * EXTRA_DAY_PENALTY
        usable = len(self.must_days.get(key) or self.prefer_days.get(key) or range(DAYS))
        return max(0, min(self.per_week[key], usable) - days) * SPREAD_PENALTY

    def total_cost(self):
        cost = 0
        teachers = {lesson[2] for lesson in self.lessons}
        for teacher in teachers:
            cost += sum(self.teacher_day_cost(teacher, day) for day in range(DAYS))
        for section in self.sections:
            cost += sum(self.section_day_cost(section, day) for day in range(DAYS))
        for (section, subject) in self.per_week:
            cost += self.section_subject_cost(section, subject)
        return cost

    def local_cost(self, keys):
        total = 0
        for key in keys:
            if key[0] == "t":
                total += self.teacher_day_cost(key[1], key[2])
            elif key[0] == "d":
                total += self.section_day_cost(key[1], key[2])
            else:
                total += self.section_subject_cost(key[1], key[2])
        return total

    # --- building ---------------------------------------------------------------------------------

    def can_place(self, lesson, day, period, over_limit=False):
        """over_limit: the usual most periods a day of a subject may be passed (never the admin's own sessions a day)."""
        section, subject, teacher = self.lessons[lesson]
        if self.grid[section][day][period] is not None or not self.teacher_free(teacher, day, period):
            return False
        if self.teacher_load.get((teacher, day), 0) >= self.max_per_day(teacher) or not self.day_allowed(section, subject, day):
            return False
        if not self.period_allowed(section, subject, period):
            return False
        same = sum(1 for other in self.grid[section][day] if other is not None and self.lessons[other][1] == subject)
        return same < self.subject_limit(section, subject) or (over_limit and (section, subject) not in self.per_day)

    def place_over_limit(self, lessons):
        """Put lessons that found no slot in any open one, more times a day than usual when that is the only room left
        (a section whose other days are full). Returns the ones still left over."""
        left = []
        for lesson in lessons:
            section = self.lessons[lesson][0]
            spots = [(abs(period - sum(1 for other in self.grid[section][day] if other is not None)), day, period)
                     for day in range(DAYS) for period in range(self.periods) if self.can_place(lesson, day, period, over_limit=True)]
            if spots:
                self.put(lesson, *min(spots)[1:])  # right after the lessons of that day, so there is no gap
            else:
                left.append(lesson)
        return left

    def slack(self, lesson):
        """How much room a lesson has to spare: the open periods left over by its teacher, or by its own days.
        The lessons with the least are placed first."""
        section, subject, teacher = self.lessons[lesson]
        info = self.teachers.get(teacher, {})
        load = sum(1 for other in self.lessons if other[2] == teacher)
        spare = open_periods(info, self.periods) - load
        days = self.must_days.get((section, subject))
        only = self.only_periods.get((section, subject))
        if days is None and only is None:
            return spare
        return min(spare, open_periods(info, self.periods, days or range(DAYS), only or ()) - self.per_week[(section, subject)])

    def place_greedily(self, rng):
        """Put every lesson in the best free slot it can have right now. Returns the lessons left over."""
        slack = {lesson: self.slack(number) for number, lesson in enumerate(self.lessons)}  # once per kind of lesson
        # The sessions of a subject with its own sessions a day are placed one after the other, to land together
        together = {lesson: rng.random() for lesson in slack if self.per_day.get(lesson[:2], 1) > 1}
        order = sorted(range(len(self.lessons)),
                       key=lambda n: (slack[self.lessons[n]], together.get(self.lessons[n]) or rng.random()))
        left = []
        for lesson in order:
            section, subject, teacher = self.lessons[lesson]
            best, best_score = None, None
            preferred = self.prefer_days.get((section, subject))
            lesson_block = self.per_day.get((section, subject), 1)
            for day in range(DAYS):
                same_today = sum(1 for o in self.grid[section][day] if o is not None and self.lessons[o][1] == subject)
                filled = sum(1 for o in self.grid[section][day] if o is not None)
                for period in range(self.periods):
                    if not self.can_place(lesson, day, period):
                        continue
                    score = same_today * 30 + abs(period - filled) * 12  # fill the day from the top, spread subjects
                    if preferred is not None and day not in preferred:
                        score += OFF_DAY_PENALTY
                    if lesson_block > 1:
                        score += self.block_score(lesson, day, period, same_today)
                    taught = [p for p in range(self.periods) if self.occupied.get((teacher, day, p))]
                    if taught:  # stay close to the teacher's other classes that day
                        score += max(0, min(abs(period - p) for p in taught) - 1) * 15
                    score += rng.random() * 8
                    if best_score is None or score < best_score:
                        best, best_score = (day, period), score
            if best is None:
                left.append(lesson)
            else:
                self.put(lesson, *best)
        return left

    def block_score(self, lesson, day, period, same_today):
        """Where a session of a subject that meets several times a day should go: next to its others of that day, or,
        for the first one, where the rest still fits after it."""
        section, subject, _ = self.lessons[lesson]
        row = self.grid[section][day]
        if same_today:
            beside = any(0 <= p < self.periods and row[p] is not None and self.lessons[row[p]][1] == subject
                         for p in (period - 1, period + 1))
            return -500 if beside else -300
        size = min(self.per_day[(section, subject)], self.per_week[(section, subject)])
        fits = period + size <= self.periods and all(self.can_place(lesson, day, p) for p in range(period, period + size))
        return 0 if fits else 300

    def improve(self, rng, steps):
        """Swap two periods (or two blocks of periods) of one section when that keeps every hard rule and lowers the cost
        (or, early on, sometimes when it raises it a little, to get out of dead ends)."""
        if not self.sections:
            return
        slots = [(d, p) for d in range(DAYS) for p in range(self.periods)]
        for step in range(steps):
            heat = 25 * (1 - step / steps) + 0.5
            section = rng.choice(self.sections)
            first, second = rng.sample(slots, 2)
            size = 1
            if section in self.block_sizes and rng.random() < 0.5:
                size = rng.choice(self.block_sizes[section])
                if max(first[1], second[1]) + size > self.periods or (first[0] == second[0] and abs(first[1] - second[1]) < size):
                    continue  # past the end of the day, or the two blocks overlap
            moves = []  # (lesson, where it is, where it goes)
            for offset in range(size):
                a, b = (first[0], first[1] + offset), (second[0], second[1] + offset)
                moves += [(self.grid[section][a[0]][a[1]], a, b), (self.grid[section][b[0]][b[1]], b, a)]
            if all(lesson is None for lesson, _, _ in moves):
                continue
            keys = {("d", section, first[0]), ("d", section, second[0])}
            for lesson, here, there in moves:
                if lesson is not None:
                    _, subject, teacher = self.lessons[lesson]
                    keys.update({("s", section, subject), ("t", teacher, here[0]), ("t", teacher, there[0])})
            before = self.local_cost(keys)
            for lesson, here, _ in moves:  # lift both out first, so they can take each other's place
                if lesson is not None:
                    self.take(lesson, *here)
            put = []
            for lesson, _, there in moves:
                if lesson is None:
                    continue
                _, subject, teacher = self.lessons[lesson]
                if (not self.teacher_free(teacher, *there) or not self.day_allowed(section, subject, there[0])
                        or not self.period_allowed(section, subject, there[1])
                        or self.teacher_load.get((teacher, there[0]), 0) >= self.max_per_day(teacher)):
                    break
                self.put(lesson, *there)
                put.append((lesson, there))
            else:
                delta = self.local_cost(keys) - before
                if delta <= 0 or rng.random() < math.exp(-delta / heat):
                    continue  # keep the swap
            for lesson, there in put:  # not allowed or not better: undo
                self.take(lesson, *there)
            for lesson, here, _ in moves:
                if lesson is not None:
                    self.put(lesson, *here)

    def gap_days(self):
        """[(section, day)] where a section has a free period between two lessons."""
        found = []
        for section in self.sections:
            for day in range(DAYS):
                used = [period for period in range(self.periods) if self.grid[section][day][period] is not None]
                if used and used[-1] - used[0] + 1 != len(used):
                    found.append((section, day))
        return found

    def slots(self):
        return [(section, day, period, self.lessons[lesson][1], self.lessons[lesson][2])
                for section in self.sections for day in range(DAYS) for period in range(self.periods)
                if (lesson := self.grid[section][day][period]) is not None]


def generate(assignments, teachers, periods, rules=None, seed=1, restarts=4, steps=20000):
    """Build a timetable.

    assignments: [{section_id, subject, teacher_id, per_week, and optionally days: the days it may be on (0-4),
        days_must: True when it may be on no other day, False when those days are only filled first,
        periods: the only periods of a day it may be in (from 0); none = any,
        per_day: its sessions on each day it meets, so 2 a week at 2 a day is on one day; None = no wish}]
    teachers: {teacher_id: {"blocked": {(day, period)}, "max_per_day": int or None, "max_gap": int or None}}
    periods: how many teaching periods a day has.
    Returns {"slots", "unplaced": [{section_id, subject, teacher_id}], "cost", "problems"}. The best of
    `restarts` tries is kept: the one that placed the most lessons, then the cheapest. With the rule no_student_gaps,
    fewer gaps come before the cost, and it tries up to STRICT_TRIES times until there are none; "gaps" lists the
    (section_id, day) that still have one.
    """
    strict = bool((rules or {}).get("no_student_gaps"))
    problems = check_inputs(assignments, teachers, periods)
    best = None
    for attempt in range(max(restarts, STRICT_TRIES) if strict else restarts):
        if strict and attempt >= restarts and not best[1]:
            break  # the usual tries are done and there is one without gaps
        rng = random.Random(seed * 1000 + attempt)
        # The first placement is quick, so try again (up to 40 times) until every lesson has a slot
        table, left = None, None
        for _ in range(40):
            candidate = Timetable(assignments, teachers, periods, rules)
            candidate_left = candidate.place_greedily(rng)
            if left is None or len(candidate_left) < len(left):
                table, left = candidate, candidate_left
            if not left:
                break
        left = table.place_over_limit(left)
        table.improve(rng, steps)
        result = (len(left), len(table.gap_days()) if strict else 0, table.total_cost(), attempt, table, left)
        if best is None or result[:3] < best[:3]:
            best = result
        if not left and result[2] == 0:
            break
    _, _, cost, _, table, left = best
    return {
        "slots": table.slots(),
        "unplaced": [{"section_id": table.lessons[n][0], "subject": table.lessons[n][1],
                      "teacher_id": table.lessons[n][2]} for n in left],
        "gaps": table.gap_days(),
        "cost": cost,
        "problems": problems,
    }


def check(slots, assignments, teachers, periods, rules=None):
    """The rules a timetable breaks, as a list of {kind, message, ...}: used after the admin swaps periods by hand.
    The same slots format as generate()."""
    table = Timetable(assignments, teachers, periods, rules)
    problems = []
    seen = {}
    for section, day, period, subject, teacher in slots:
        key = (teacher, day, period)
        if key in seen:
            problems.append({"kind": "teacher_double", "teacher_id": teacher, "day": day, "period": period,
                             "message": "A teacher is in two classes at the same time."})
        seen[key] = section
        if table.blocked(teacher, day, period):
            problems.append({"kind": "teacher_blocked", "teacher_id": teacher, "day": day, "period": period,
                             "message": "A teacher is placed in a period they cannot teach."})
        if not table.day_allowed(section, subject, day):
            problems.append({"kind": "wrong_day", "section_id": section, "subject": subject, "day": day, "period": period,
                             "message": f"{subject} is on a day it is not allowed on."})
        if not table.period_allowed(section, subject, period):
            problems.append({"kind": "wrong_period", "section_id": section, "subject": subject, "day": day, "period": period,
                             "message": f"{subject} is in a period it is not allowed in."})
    placed = {}
    by_teacher_day = {}
    by_section_day = {}
    for section, day, period, subject, teacher in slots:
        placed[(section, subject, teacher)] = placed.get((section, subject, teacher), 0) + 1
        by_teacher_day.setdefault((teacher, day), []).append(period)
        by_section_day.setdefault((section, day), []).append((period, subject))
    for item in assignments:
        have = placed.get((item["section_id"], item["subject"], item["teacher_id"]), 0)
        if have != item["per_week"]:
            problems.append({"kind": "wrong_count", "section_id": item["section_id"], "subject": item["subject"],
                             "message": f"{item['subject']} has {have} periods, it needs {item['per_week']}."})
        if item.get("per_day"):
            days = len({slot[1] for slot in slots if slot[0] == item["section_id"] and slot[3] == item["subject"]})
            needed = days_needed(item["per_week"], item["per_day"])
            if days > needed:
                problems.append({"kind": "too_many_days", "section_id": item["section_id"], "subject": item["subject"],
                                 "message": f"{item['subject']} is on {days} days a week, it should be on {needed}."})
    for (teacher, day), taught in by_teacher_day.items():
        taught.sort()
        if len(taught) > table.max_per_day(teacher):
            problems.append({"kind": "too_long_day", "teacher_id": teacher, "day": day,
                             "message": "A teacher teaches more periods in a day than allowed."})
        for before, after in zip(taught, taught[1:]):
            if after - before - 1 > table.max_gap(teacher):
                problems.append({"kind": "long_gap", "teacher_id": teacher, "day": day,
                                 "message": "A teacher has a long gap between two classes."})
    for (section, day), items in by_section_day.items():
        counts = {}
        for _, subject in items:
            counts[subject] = counts.get(subject, 0) + 1
        for subject, count in counts.items():
            limit = table.subject_limit(section, subject)
            if count > limit:
                problems.append({"kind": "too_many_subject", "section_id": section, "day": day, "subject": subject,
                                 "message": f"{subject} is more than {limit} times in one day."})
        periods_used = sorted(period for period, _ in items)
        if periods_used and periods_used != list(range(periods_used[0], periods_used[-1] + 1)):
            problems.append({"kind": "hole", "section_id": section, "day": day,
                             "message": "A section has a free period between two lessons."})
    return problems
