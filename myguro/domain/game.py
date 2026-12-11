"""Game mode rules: seconds per question, game points for speed and streaks, and the leaderboard order."""

from myguro.errors import ValidationError

GAME_SECONDS = (10, 20, 30, 60)  # the choices the teacher has for each question's timer
# Extra seconds the server allows after the timer runs out, for the time the answer takes to travel (a slow
# phone network). The student's own screen still stops at 0.
GRACE_SECONDS = 2
BASE_POINTS = 600  # a fully right answer, however slow
SPEED_POINTS = 400  # added for answering at once, less the longer it took, none at the last second
STREAK_STEP = 100  # each right answer in a row after the first adds this much ...
MAX_STREAK_BONUS = 500  # ... up to this
TOP_FOR_STUDENTS = 5  # how many places students see on the leaderboard (they always see their own)


def clean_game_seconds(value):
    """The posted game setting: None (an ordinary sheet) or one of GAME_SECONDS."""
    if value is None or value == "":
        return None
    if isinstance(value, int) and not isinstance(value, bool) and value in GAME_SECONDS:
        return value
    raise ValidationError("Choose how many seconds each question has.")


def seconds_used(shown_at, answered_at, limit):
    """How long the student took, from 0 to the limit."""
    return min(max(answered_at - shown_at, 0), limit)


def in_time(shown_at, answered_at, limit):
    """True when the answer came before the timer ran out (with GRACE_SECONDS for the network)."""
    return answered_at - shown_at <= limit + GRACE_SECONDS


def next_streak(streak, fully_right):
    """Right answers in a row: one more after a fully right answer, back to 0 otherwise."""
    return streak + 1 if fully_right else 0


def game_points(earned, possible, used, limit, streak):
    """Game points for one answer. earned / possible are the question's real points (a half-right fill in the blank
    gets half); used = seconds taken; streak = right answers in a row including this one.
    game_points(1, 1, 0, 20, 1) -> 1000; game_points(1, 1, 20, 20, 1) -> 600; game_points(0, 1, 3, 20, 0) -> 0"""
    if not possible or not earned:
        return 0
    share = earned / possible
    points = BASE_POINTS * share + SPEED_POINTS * share * (1 - used / limit)
    if earned == possible and streak > 1:
        points += min((streak - 1) * STREAK_STEP, MAX_STREAK_BONUS)
    return round(points)


def ranked(rows):
    """Leaderboard rows ({points, right, name, ...}) in order, each with its place. Equal points and right answers
    share a place (1, 2, 2, 4), so two students who did the same are never told one beat the other."""
    rows = sorted(rows, key=lambda row: (-row["points"], -row["right"], row["name"].lower()))
    result = []
    for index, row in enumerate(rows):
        same = result and (result[-1]["points"], result[-1]["right"]) == (row["points"], row["right"])
        result.append({**row, "rank": result[-1]["rank"] if same else index + 1})
    return result


def short_name(first_name, last_name, full_name):
    """How a classmate is shown to other students: "Ana B." (the full name only when the parts are missing)."""
    if first_name and last_name:
        return f"{first_name.split()[0]} {last_name[0]}."
    return full_name
