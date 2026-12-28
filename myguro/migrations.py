"""Bringing a database made by an older version of schema.sql up to date. Existing data is kept.

CREATE TABLE IF NOT EXISTS (schema.sql) skips tables that already exist, so changed tables
are handled here: upgrade_old_tables() runs before schema.sql, add_missing_columns() after.
"""

from datetime import date, datetime, timezone

from myguro.config import SCHOOL_TIMEZONE
from myguro.domain.accounts import display_name, guess_name_parts
from myguro.domain.deped_calendar import LOCAL_HOLIDAYS, SCHOOL_EVENTS
from myguro.domain.terms import DEPED_TERMS, DEPED_YEAR_NAME, term_for_day

DEPED_CALENDAR_SETTING = "deped_calendar_2026_loaded"  # a new school year's list gets a new key
DEPED_TERMS_SETTING = "deped_terms_2026_loaded"
ASSIGNMENT_TERMS_SETTING = "assignment_terms_filled"

# Tables from before students became accounts (when they joined with a class code + PIN).
OLD_CLASS_TABLES = ["submission_answers", "submissions", "questions", "activities", "students", "classes"]


# Tables from before activities belonged to the teacher (they had a class_id).
OLD_ACTIVITY_TABLES = ["submission_answers", "submissions", "questions", "activities"]


def upgrade_old_tables(db):
    """Update a database made by an older version of schema.sql. Accounts are kept.

    CREATE TABLE IF NOT EXISTS skips tables that already exist, so changed tables are
    handled here. Returns the tables renamed to <table>_old to be rebuilt: init_db() copies
    their rows into the new tables made by schema.sql.
    """
    tables = {row["name"] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}

    # Old class tables: there was no page to fill them yet, so they are only dropped when empty.
    if "students" in tables:
        for table in OLD_CLASS_TABLES:
            if db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]:
                raise RuntimeError(f"Can't upgrade: the old {table} table has data.")
        for table in OLD_CLASS_TABLES:
            db.execute(f"DROP TABLE {table}")
        db.commit()

    # Activities used to belong to one class (class_id); now they belong to the teacher.
    # There was no page to make activities yet, so these are only dropped when empty.
    if "activities" in tables:
        activity_columns = [row["name"] for row in db.execute("PRAGMA table_info(activities)")]
        if "class_id" in activity_columns:
            for table in OLD_ACTIVITY_TABLES:
                if db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]:
                    raise RuntimeError(f"Can't upgrade: the old {table} table has data.")
            for table in OLD_ACTIVITY_TABLES:
                db.execute(f"DROP TABLE {table}")
            db.commit()

    # Questions now belong to a section (section_id). There was no page to make questions
    # yet, so the old table is only dropped when empty.
    if "questions" in tables:
        question_columns = [row["name"] for row in db.execute("PRAGMA table_info(questions)")]
        if question_columns and "section_id" not in question_columns:
            if db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]:
                raise RuntimeError("Can't upgrade: the old questions table has data.")
            db.execute("DROP TABLE questions")
            db.commit()

    # activity_classes was replaced by assignments before anything could be assigned,
    # so it is only dropped when empty. (Old databases also keep an unused activities.status.)
    if "activity_classes" in tables:
        if db.execute("SELECT COUNT(*) FROM activity_classes").fetchone()[0]:
            raise RuntimeError("Can't upgrade: the old activity_classes table has data.")
        db.execute("DROP TABLE activity_classes")
        db.commit()

    # Submissions now belong to an assignment and can be saved before submitting.
    # Nothing could be submitted before, so the old tables are only dropped when empty.
    if "submissions" in tables:
        submission_columns = [row["name"] for row in db.execute("PRAGMA table_info(submissions)")]
        if submission_columns and "assignment_id" not in submission_columns:
            for table in ("submission_answers", "submissions"):
                if db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]:
                    raise RuntimeError(f"Can't upgrade: the old {table} table has data.")
            db.execute("DROP TABLE submission_answers")
            db.execute("DROP TABLE submissions")
            db.commit()

    # users allowed only admin and teacher, then admin, teacher and student; now supervisor too.
    # SQLite can't change a CHECK, so the table is rebuilt (rows are copied back by init_db).
    rebuilt = []
    users = db.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'").fetchone()
    if users and "'supervisor'" not in users["sql"]:
        rename_for_rebuild(db, "users")
        rebuilt.append("users")

    # A student can now submit more than once (attempt 1, 2, ...): the one-per-student
    # UNIQUE rule changed, so the table is rebuilt. Existing work becomes attempt 1.
    submission_columns = [row["name"] for row in db.execute("PRAGMA table_info(submissions)")]
    if submission_columns and "attempt" not in submission_columns:
        rename_for_rebuild(db, "submissions")
        rebuilt.append("submissions")

    # A sheet can now be given to students directly: class_id may be NULL. SQLite can't drop a
    # NOT NULL, so the table is rebuilt. Rows and ids are kept (submissions point to them).
    class_column = [row for row in db.execute("PRAGMA table_info(assignments)") if row["name"] == "class_id"]
    if class_column and class_column[0]["notnull"]:
        rename_for_rebuild(db, "assignments")
        rebuilt.append("assignments")
    return rebuilt


def rename_for_rebuild(db, table):
    """Rename table to <table>_old; schema.sql then makes the new table and init_db() copies
    the rows back (copy_old_rows).

    Other tables' REFERENCES <table> must keep that name so they point to the new table.
    SQLite rewrites them on rename unless legacy_alter_table is ON *and* foreign_keys is OFF
    (foreign_keys can only be switched outside a transaction, hence the commit first).
    """
    db.commit()
    db.execute("PRAGMA foreign_keys = OFF")
    db.execute("PRAGMA legacy_alter_table = ON")
    db.execute(f"ALTER TABLE {table} RENAME TO {table}_old")
    db.execute("PRAGMA legacy_alter_table = OFF")
    db.execute("PRAGMA foreign_keys = ON")


def copy_old_rows(db, table):
    """Copy the rows of <table>_old into the new <table> (the columns both have), then drop it."""
    new_columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
    columns = ", ".join(row["name"] for row in db.execute(f"PRAGMA table_info({table}_old)")
                        if row["name"] in new_columns)
    db.execute(f"INSERT INTO {table} ({columns}) SELECT {columns} FROM {table}_old")
    db.execute(f"DROP TABLE {table}_old")
    db.commit()


def add_missing_columns(db):
    """CREATE TABLE IF NOT EXISTS skips tables that already exist, so new columns are
    added here for databases created before the column existed."""
    if "strand" not in [row["name"] for row in db.execute("PRAGMA table_info(schedule_sections)")]:
        db.execute("ALTER TABLE schedule_sections ADD COLUMN strand TEXT NOT NULL DEFAULT ''")
    if "days" not in [row["name"] for row in db.execute("PRAGMA table_info(schedule_assignments)")]:
        db.execute("ALTER TABLE schedule_assignments ADD COLUMN days TEXT NOT NULL DEFAULT ''")
        db.execute("ALTER TABLE schedule_assignments ADD COLUMN days_must INTEGER NOT NULL DEFAULT 1")
    if "per_day" not in [row["name"] for row in db.execute("PRAGMA table_info(schedule_assignments)")]:
        db.execute("ALTER TABLE schedule_assignments ADD COLUMN per_day INTEGER")
    if "periods" not in [row["name"] for row in db.execute("PRAGMA table_info(schedule_assignments)")]:
        db.execute("ALTER TABLE schedule_assignments ADD COLUMN periods TEXT NOT NULL DEFAULT ''")
    user_columns = [row["name"] for row in db.execute("PRAGMA table_info(users)")]
    if "last_login_at" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN last_login_at TEXT")
    if "grade" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN grade TEXT NOT NULL DEFAULT ''")
    if "section" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN section TEXT NOT NULL DEFAULT ''")
    if "gender" not in user_columns:
        # Empty for everyone: the admin sets it (batch edit, or when editing an account).
        db.execute("ALTER TABLE users ADD COLUMN gender TEXT NOT NULL DEFAULT ''")
    if "activated" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN activated INTEGER NOT NULL DEFAULT 1")
        # Disabled students with no class and no work were never used: still fresh.
        db.execute(
            "UPDATE users SET activated = 0 WHERE role = 'student' AND active = 0 "
            "AND id NOT IN (SELECT student_id FROM class_students) "
            "AND id NOT IN (SELECT student_id FROM submissions)"
        )
    if "last_name" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN last_name TEXT NOT NULL DEFAULT ''")
        db.execute("ALTER TABLE users ADD COLUMN first_name TEXT NOT NULL DEFAULT ''")
        db.execute("ALTER TABLE users ADD COLUMN middle_initial TEXT NOT NULL DEFAULT ''")
        split_old_names(db)

    recovery_columns = [row["name"] for row in db.execute("PRAGMA table_info(recovery_codes)")]
    if recovery_columns and "uses_left" not in recovery_columns:
        db.execute("ALTER TABLE recovery_codes ADD COLUMN uses_left INTEGER NOT NULL DEFAULT 3")

    activity_columns = [row["name"] for row in db.execute("PRAGMA table_info(activities)")]
    if "max_attempts" not in activity_columns:
        db.execute("ALTER TABLE activities ADD COLUMN max_attempts INTEGER DEFAULT 1")
    if "deleted_at" not in activity_columns:
        db.execute("ALTER TABLE activities ADD COLUMN deleted_at TEXT")
    if "game_seconds" not in activity_columns:
        db.execute("ALTER TABLE activities ADD COLUMN game_seconds INTEGER")  # NULL: every older sheet is not a game
    assignment_columns = [row["name"] for row in db.execute("PRAGMA table_info(assignments)")]
    if "scores_released" not in assignment_columns:
        db.execute("ALTER TABLE assignments ADD COLUMN scores_released INTEGER NOT NULL DEFAULT 0")
    if "status" not in assignment_columns:
        db.execute("ALTER TABLE assignments ADD COLUMN status TEXT NOT NULL DEFAULT 'not_started' "
                   "CHECK (status IN ('not_started', 'open', 'closed'))")
        # What students could see before stays open; only new assignments start not started. This
        # runs once, when the column is added, so a teacher's later Close is never undone. The old
        # is_open and sheet-level "published" columns stay in old databases, unused.
        if "is_open" in assignment_columns:
            db.execute("UPDATE assignments SET status = 'open' WHERE is_open = 1")
        elif "published" in activity_columns:
            db.execute("UPDATE assignments SET status = 'open' "
                       "WHERE activity_id IN (SELECT id FROM activities WHERE published = 1)")
        else:
            db.execute("UPDATE assignments SET status = 'open'")
    if "reopened_at" not in assignment_columns:
        # Re-opens from before this column are unknown, so their work is not made late afterwards.
        db.execute("ALTER TABLE assignments ADD COLUMN reopened_at TEXT")

    submission_columns = [row["name"] for row in db.execute("PRAGMA table_info(submissions)")]
    if "auto_submitted" not in submission_columns:
        db.execute("ALTER TABLE submissions ADD COLUMN auto_submitted INTEGER NOT NULL DEFAULT 0")
    if "paper" not in submission_columns:
        db.execute("ALTER TABLE submissions ADD COLUMN paper INTEGER NOT NULL DEFAULT 0")
        db.execute("ALTER TABLE submissions ADD COLUMN paper_score INTEGER")
        db.execute("ALTER TABLE submissions ADD COLUMN note TEXT NOT NULL DEFAULT ''")
    if "done_sections" not in submission_columns:
        # Attempts from before had no parts marked as done: their students go through the parts again.
        db.execute("ALTER TABLE submissions ADD COLUMN done_sections TEXT NOT NULL DEFAULT '[]'")

    add_school_years(db)

    answer_columns = [row["name"] for row in db.execute("PRAGMA table_info(submission_answers)")]
    if "feedback" not in answer_columns:
        db.execute("ALTER TABLE submission_answers ADD COLUMN feedback TEXT NOT NULL DEFAULT ''")

    section_columns = [row["name"] for row in db.execute("PRAGMA table_info(activity_sections)")]
    if "kind" not in section_columns:
        db.execute(
            "ALTER TABLE activity_sections ADD COLUMN kind TEXT NOT NULL DEFAULT 'text' "
            "CHECK (kind IN ('text', 'activity'))"
        )
    if "description_format" not in section_columns:
        db.execute(
            "ALTER TABLE activity_sections ADD COLUMN description_format TEXT NOT NULL DEFAULT 'plain' "
            "CHECK (description_format IN ('plain', 'rich'))"
        )
    holiday_columns = [row["name"] for row in db.execute("PRAGMA table_info(local_holidays)")]
    if holiday_columns and "description" not in holiday_columns:
        db.execute("ALTER TABLE local_holidays ADD COLUMN description TEXT NOT NULL DEFAULT ''")
    log_columns = [row["name"] for row in db.execute("PRAGMA table_info(activity_log)")]
    if "device" not in log_columns:
        db.execute("ALTER TABLE activity_log ADD COLUMN device TEXT NOT NULL DEFAULT ''")
    db.commit()


def load_deped_calendar(db):
    """Put the DepEd calendar into the database, once. The setting remembers it, so an event the admin
    deleted does not come back when the app restarts."""
    if db.execute("SELECT 1 FROM settings WHERE key = ?", (DEPED_CALENDAR_SETTING,)).fetchone():
        return
    db.executemany("INSERT INTO school_events (start_day, end_day, name) VALUES (?, ?, ?)", SCHOOL_EVENTS)
    for day, name in LOCAL_HOLIDAYS:
        # The admin may have added these by hand already.
        if not db.execute("SELECT 1 FROM local_holidays WHERE day = ? AND name = ? COLLATE NOCASE", (day, name)).fetchone():
            db.execute("INSERT INTO local_holidays (day, name) VALUES (?, ?)", (day, name))
    db.execute("INSERT INTO settings (key, value) VALUES (?, '1')", (DEPED_CALENDAR_SETTING,))
    db.commit()


def add_terms(db):
    """Terms (item 70): the assignments' term_id column; DepEd's three terms for SY 2026-2027, once (the setting
    keeps a term the admin deleted from coming back); and, once, each assignment made before terms existed put
    in the term of the day it was given. Safe to run again."""
    if "term_id" not in [row["name"] for row in db.execute("PRAGMA table_info(assignments)")]:
        db.execute("ALTER TABLE assignments ADD COLUMN term_id INTEGER REFERENCES terms (id)")
    if not db.execute("SELECT 1 FROM settings WHERE key = ?", (DEPED_TERMS_SETTING,)).fetchone():
        year = db.execute("SELECT id FROM school_years WHERE name = ?", (DEPED_YEAR_NAME,)).fetchone()
        if year and not db.execute("SELECT 1 FROM terms WHERE school_year_id = ?", (year["id"],)).fetchone():
            db.executemany("INSERT INTO terms (school_year_id, name, start_day, end_day) VALUES (?, ?, ?, ?)",
                           [(year["id"], *term) for term in DEPED_TERMS])
        db.execute("INSERT INTO settings (key, value) VALUES (?, '1')", (DEPED_TERMS_SETTING,))
    if not db.execute("SELECT 1 FROM settings WHERE key = ?", (ASSIGNMENT_TERMS_SETTING,)).fetchone():
        terms = {}
        for row in db.execute("SELECT id, school_year_id, assigned_at FROM assignments WHERE term_id IS NULL").fetchall():
            if row["school_year_id"] not in terms:
                terms[row["school_year_id"]] = db.execute(
                    "SELECT * FROM terms WHERE school_year_id = ? ORDER BY start_day, id", (row["school_year_id"],)).fetchall()
            # assigned_at is UTC; the term follows the school's calendar day
            given = datetime.fromisoformat(row["assigned_at"]).replace(tzinfo=timezone.utc).astimezone(SCHOOL_TIMEZONE)
            term = term_for_day(terms[row["school_year_id"]], given.date().isoformat())
            if term:
                db.execute("UPDATE assignments SET term_id = ? WHERE id = ?", (term["id"], row["id"]))
        db.execute("INSERT INTO settings (key, value) VALUES (?, '1')", (ASSIGNMENT_TERMS_SETTING,))
    db.commit()


def default_year_name(today):
    """The school year a day falls in (the year starts in June): 2026-10-21 -> "2026-2027"."""
    start = today.year if today.month >= 6 else today.year - 1
    return f"{start}-{start + 1}"


def add_school_years(db):
    """School years: the columns, the first year for data made before years existed, and the
    one-direct-assignment-per-sheet-and-year index. Safe to run again."""
    for table, column in (("classes", "school_year_id"), ("assignments", "school_year_id"),
                          ("users", "view_year_id")):
        if column not in [row["name"] for row in db.execute(f"PRAGMA table_info({table})")]:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} INTEGER REFERENCES school_years (id)")

    if db.execute("SELECT 1 FROM school_years").fetchone() is None:
        db.execute("INSERT INTO school_years (name) VALUES (?)", (default_year_name(date.today()),))
    current = db.execute("SELECT value FROM settings WHERE key = 'current_school_year'").fetchone()
    if current is None:
        first = db.execute("SELECT id FROM school_years ORDER BY id LIMIT 1").fetchone()["id"]
        db.execute("INSERT INTO settings (key, value) VALUES ('current_school_year', ?)", (str(first),))
        current_id = first
    else:
        current_id = int(current["value"])
    # Everything made before school years existed belongs to the first year.
    db.execute("UPDATE classes SET school_year_id = ? WHERE school_year_id IS NULL", (current_id,))
    db.execute("UPDATE assignments SET school_year_id = ? WHERE school_year_id IS NULL", (current_id,))

    db.execute("DROP INDEX IF EXISTS one_direct_assignment_per_activity")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_direct_assignment_per_activity_year "
               "ON assignments (activity_id, school_year_id) WHERE class_id IS NULL")


def split_old_names(db):
    """Teachers and students saved with one name ("Juan Dela Cruz") get Last, First, M.I.
    (a guess: commas if any, else the last word is the last name; the admin can fix it)."""
    for row in db.execute("SELECT id, name FROM users WHERE role IN ('teacher', 'student')").fetchall():
        last, first, middle = guess_name_parts(row["name"])
        db.execute("UPDATE users SET last_name = ?, first_name = ?, middle_initial = ?, name = ? WHERE id = ?",
                   (last, first, middle, display_name(last, first, middle), row["id"]))

