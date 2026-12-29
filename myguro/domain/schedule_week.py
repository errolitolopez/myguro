"""The school's days and class hours, which the admin can change: what a week of the schedule looks like.

Everywhere else in the schedule a day and a period are places in this week, from 0: with Monday, Tuesday and Saturday as
the school days, day 2 is Saturday. No Flask and no SQL.
"""

import json
from dataclasses import dataclass

from myguro.errors import ValidationError

DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MAX_PERIODS = 14
LONGEST_HEALTH_BREAK = 30  # minutes; more time than this between two periods is only called a break (lunch)


def minutes_of(clock):
    """"6:50" -> 410, the minutes since midnight."""
    hour, minute = clock.split(":")
    return int(hour) * 60 + int(minute)


def clean_clock(value):
    """"06:50" -> "6:50" (24 hours), or None when it is not a time."""
    parts = value.split(":") if isinstance(value, str) else []
    if len(parts) != 2 or not all(part.isascii() and part.isdecimal() and len(part) <= 2 for part in parts) or len(parts[1]) != 2:
        return None
    hour, minute = int(parts[0]), int(parts[1])
    return f"{hour}:{minute:02d}" if hour < 24 and minute < 60 else None


def twelve_hour(clock):
    """"13:05" -> ("1:05", "PM")."""
    hour, minute = clock.split(":")
    return f"{int(hour) % 12 or 12}:{minute}", "PM" if int(hour) >= 12 else "AM"


@dataclass(frozen=True)
class Week:
    days: tuple   # the school days, 0 = Monday ... 6 = Sunday, in order
    times: tuple  # (start, end) of each period in 24 hours, in the order of the day

    @property
    def day_names(self):
        return [DAY_NAMES[day] for day in self.days]

    @property
    def day_count(self):
        return len(self.days)

    @property
    def period_count(self):
        return len(self.times)

    @property
    def slots(self):
        """How many periods a week has."""
        return len(self.days) * len(self.times)

    @property
    def lengths(self):
        return [minutes_of(end) - minutes_of(start) for start, end in self.times]

    @property
    def minutes(self):
        """The usual length of a period: the most common one (the first of them on a tie)."""
        return max(self.lengths, key=self.lengths.count)

    def pause_after(self, period):
        """The minutes between this period and the next; 0 when there are none, or after the last one."""
        if period + 1 >= len(self.times):
            return 0
        return minutes_of(self.times[period + 1][0]) - minutes_of(self.times[period][1])

    def label(self, period):
        """"6:00 - 6:50", or "1:00 - 1:50 PM" when it ends in the afternoon."""
        (start, _), (end, half) = (twelve_hour(clock) for clock in self.times[period])
        return f"{start} - {end}{' PM' if half == 'PM' else ''}"

    def periods_json(self):
        return [{"label": self.label(period), "break_after": self.pause_after(period) > 0,
                 "long_break": self.pause_after(period) > LONGEST_HEALTH_BREAK} for period in range(self.period_count)]

    def dumps(self):
        return json.dumps({"days": self.days, "times": self.times})


def load_week(saved):
    """The Week from its saved text; the default until the admin changed it."""
    if not saved:
        return DEFAULT_WEEK
    data = json.loads(saved)
    return Week(tuple(data["days"]), tuple(tuple(pair) for pair in data["times"]))


# Six periods in the morning, with the health break after the third one.
DEFAULT_WEEK = Week((0, 1, 2, 3, 4), (("6:00", "6:50"), ("6:50", "7:40"), ("7:40", "8:30"), ("8:45", "9:35"),
                                      ("9:35", "10:25"), ("10:25", "11:15")))


def make_week(days, times):
    """A checked Week from the day numbers and [(start, end)] in the order of the day."""
    if not isinstance(days, list) or not all(type(day) is int and 0 <= day < len(DAY_NAMES) for day in days):
        raise ValidationError("Choose the days again.")
    if not days:
        raise ValidationError("Choose at least one school day.")
    if not times:
        raise ValidationError("Add at least one period.")
    if len(times) > MAX_PERIODS:
        raise ValidationError(f"A day can have at most {MAX_PERIODS} periods.")
    for start, end in times:
        if minutes_of(end) <= minutes_of(start):
            raise ValidationError(f"The period {start} to {end} must end after it starts.")
    for (start, end), (next_start, next_end) in zip(times, times[1:]):
        if minutes_of(next_start) < minutes_of(end):
            raise ValidationError(f"The periods {start} to {end} and {next_start} to {next_end} overlap.")
    return Week(tuple(sorted(set(days))), tuple(tuple(pair) for pair in times))


def clean_week(data, old_count):
    """(Week, [the old place of each period, or None for a new one]) from what the admin saved:
    {"days": [0, 1], "periods": [{"start": "06:00", "end": "06:50", "was": 0}]}. The periods are put in order of time."""
    periods, rows = data.get("periods"), []
    if not isinstance(periods, list) or not all(isinstance(item, dict) for item in periods):
        raise ValidationError("Write the class hours again.")
    for item in periods:
        start, end, was = clean_clock(item.get("start")), clean_clock(item.get("end")), item.get("was")
        if start is None or end is None:
            raise ValidationError("Write the start and end time of every period.")
        if was is not None and not (type(was) is int and 0 <= was < old_count):
            raise ValidationError("Write the class hours again.")
        rows.append((start, end, was))
    kept = [was for _, _, was in rows if was is not None]
    if len(set(kept)) != len(kept):
        raise ValidationError("Write the class hours again.")
    rows.sort(key=lambda row: minutes_of(row[0]))
    return make_week(data.get("days"), [row[:2] for row in rows]), [row[2] for row in rows]
