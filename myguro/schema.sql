-- myguro tables. Safe to run again: existing tables and data are kept.

-- All accounts. There is no sign-up: the admin creates teachers, students and supervisors
-- (a supervisor can only read the activity log).
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    -- Shown and sorted as "Last, First M." (built from the three parts below; the admin
    -- account has only this)
    name TEXT NOT NULL,
    last_name TEXT NOT NULL DEFAULT '',
    first_name TEXT NOT NULL DEFAULT '',
    middle_initial TEXT NOT NULL DEFAULT '',
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'teacher', 'student', 'supervisor')),
    must_change_password INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    -- 0 = never enabled (a fresh student: can still be deleted); set to 1 the first time
    -- the account is enabled and never goes back, even if it is deactivated later
    activated INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    -- UTC time of the last successful login; NULL = not recorded yet (only logins after this column was added count)
    last_login_at TEXT,
    -- Students only, both optional (an irregular student may have no section): "Grade 6", "Rizal"
    grade TEXT NOT NULL DEFAULT '',
    section TEXT NOT NULL DEFAULT '',
    -- 'male' or 'female', required when an account is made or edited; '' = an account from
    -- before gender was asked for, until the admin sets it (the admin account has none)
    gender TEXT NOT NULL DEFAULT '',
    -- The school year this person is looking at; NULL = the current one (see school_years)
    view_year_id INTEGER REFERENCES school_years (id)
);

-- School years, like "2026-2027". Which one is the current year is a setting
-- (current_school_year). Classes and assignments belong to one year; a past year is read-only.
CREATE TABLE IF NOT EXISTS school_years (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- The terms of a school year (DepEd's Term 1-3, or quarters), set by the admin. Days are "YYYY-MM-DD"
-- (school time), both included; the terms of one year never overlap. Work given to a class goes into a term.
CREATE TABLE IF NOT EXISTS terms (
    id INTEGER PRIMARY KEY,
    school_year_id INTEGER NOT NULL REFERENCES school_years (id),
    name TEXT NOT NULL,
    start_day TEXT NOT NULL,
    end_day TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS classes (
    id INTEGER PRIMARY KEY,
    teacher_id INTEGER NOT NULL REFERENCES users (id),
    school_year_id INTEGER REFERENCES school_years (id),
    name TEXT NOT NULL,
    subject TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Which students are in which class. A student can be in several classes (one per subject).
CREATE TABLE IF NOT EXISTS class_students (
    class_id INTEGER NOT NULL REFERENCES classes (id),
    student_id INTEGER NOT NULL REFERENCES users (id),
    added_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (class_id, student_id)
);

-- Attendance the teacher types in from the paper record: one mark per student per class per day
-- (day is "YYYY-MM-DD", school time). No row = not marked.
CREATE TABLE IF NOT EXISTS attendance (
    class_id INTEGER NOT NULL REFERENCES classes (id),
    student_id INTEGER NOT NULL REFERENCES users (id),
    day TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('present', 'late', 'absent', 'excused')),
    PRIMARY KEY (class_id, student_id, day)
);

-- A learning activity sheet. It belongs to the teacher who wrote it, so the same sheet
-- can be given to several classes (assignments). A sheet with no assignments is a draft.
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY,
    teacher_id INTEGER NOT NULL REFERENCES users (id),
    title TEXT NOT NULL,
    subject TEXT NOT NULL DEFAULT '',
    max_attempts INTEGER DEFAULT 1,  -- how many times a student may submit; NULL = unlimited
    -- Game mode: students play it one question at a time with this many seconds for each, for points and a
    -- leaderboard. NULL = an ordinary sheet. A game has no short answers (nobody could score them in time).
    game_seconds INTEGER,
    -- Set when the teacher deletes a sheet that was given to students: it is hidden from the teacher's
    -- list and from students, with its assignments and answers kept, so it can be restored.
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- The parts of a sheet (like "I. Title of the Lesson", "III. Pre-test"), in position order.
-- kind: 'text' = a title + description only; 'activity' = a title + directions + questions.
CREATE TABLE IF NOT EXISTS activity_sections (
    id INTEGER PRIMARY KEY,
    activity_id INTEGER NOT NULL REFERENCES activities (id),
    position INTEGER NOT NULL,
    kind TEXT NOT NULL DEFAULT 'text' CHECK (kind IN ('text', 'activity')),
    title TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',  -- the text, or the directions of an activity
    -- 'plain' = typed text; 'rich' = HTML (bold, italic, lists) cleaned by domain/richtext.py
    description_format TEXT NOT NULL DEFAULT 'plain' CHECK (description_format IN ('plain', 'rich'))
);

-- A sheet given to a class: to everyone in it (also students added later), or only to the
-- students in assignment_students. due_date is optional ("2026-10-15", Philippine time);
-- students can still submit after it, marked late.
-- class_id NULL = a direct assignment: given to the students in assignment_students only, who
-- need not be in any class (everyone is ignored). One per activity (see the index below).
CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY,
    activity_id INTEGER NOT NULL REFERENCES activities (id),
    class_id INTEGER REFERENCES classes (id),
    -- The year of the class; for a direct assignment, the year it was given in
    school_year_id INTEGER REFERENCES school_years (id),
    everyone INTEGER NOT NULL DEFAULT 1,
    due_date TEXT,
    -- 0 = students don't see their scores yet (so answers can't be passed around); the teacher releases them
    scores_released INTEGER NOT NULL DEFAULT 0,
    -- not_started: students given the sheet don't see it yet. open: they can answer it. closed: final, every
    -- unfinished attempt was submitted; students can only read it. The teacher can re-open it. Each class or
    -- group has its own status, so one sheet can be open for one class and closed for another
    status TEXT NOT NULL DEFAULT 'not_started' CHECK (status IN ('not_started', 'open', 'closed')),
    -- When the teacher last re-opened it after a close (UTC); NULL = never. Every submission after a
    -- re-open is late, because the students had their chance before the close
    reopened_at TEXT,
    -- The term it counts in (the gradebook and lists can show one term). Set from the day it is given; the
    -- teacher can move it. NULL = no term (the year has no terms, or the term was deleted)
    term_id INTEGER REFERENCES terms (id),
    assigned_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (activity_id, class_id)
);

-- UNIQUE treats NULLs as different, so "one direct assignment per activity and school year"
-- needs its own index (made in migrations.py, after the school_year_id column exists).

CREATE TABLE IF NOT EXISTS assignment_students (
    assignment_id INTEGER NOT NULL REFERENCES assignments (id),
    student_id INTEGER NOT NULL REFERENCES users (id),
    PRIMARY KEY (assignment_id, student_id)
);

-- A student the teacher excluded from one assignment (for example absent): they don't see it and
-- can't answer it until added back. Their saved answers are kept.
CREATE TABLE IF NOT EXISTS assignment_exclusions (
    assignment_id INTEGER NOT NULL REFERENCES assignments (id),
    student_id INTEGER NOT NULL REFERENCES users (id),
    excluded_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (assignment_id, student_id)
);

-- The questions of an activity section, in position order.
-- type: multiple_choice, true_false, identification, fill_blank, matching, short_answer (checked in app.py, so new
-- types can be added without rebuilding the table). choices and answer are JSON:
--   multiple_choice: choices ["Hinduism", ...], answer 1 (the index of the correct choice)
--   true_false:      answer true / false
--   identification:  answer ["Taoism", "Daoism"] (any of them is correct)
--   fill_blank:      prompt has ___ for each blank, answer [["Buddhism"], ["China"]] (per blank)
--   matching:        choices = Column B texts, answer [{"item": "Hinduism", "match": 2}, ...] (Column A item +
--                    index of its Column B choice); prompt = the instruction line
--   short_answer:    a short essay the teacher scores; answer "key points..." (optional guide, may be "")
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY,
    activity_id INTEGER NOT NULL REFERENCES activities (id),
    section_id INTEGER NOT NULL REFERENCES activity_sections (id),
    position INTEGER NOT NULL,
    type TEXT NOT NULL,
    prompt TEXT NOT NULL,
    choices TEXT,
    answer TEXT NOT NULL,
    points INTEGER NOT NULL DEFAULT 1
);

-- A student's work on an assignment, one row per attempt (1, 2, ... up to the activity's
-- max_attempts). Answers are saved while they work (submitted_at is NULL); submitting sets
-- submitted_at, checks the answers, and marks it late if it was after the due date.
-- The latest submitted attempt is the one that counts (a paper score is an attempt too).
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY,
    assignment_id INTEGER NOT NULL REFERENCES assignments (id),
    student_id INTEGER NOT NULL REFERENCES users (id),
    attempt INTEGER NOT NULL DEFAULT 1,
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    submitted_at TEXT,
    late INTEGER NOT NULL DEFAULT 0,
    -- Paper: the student answered on paper and the teacher typed in the total score.
    paper INTEGER NOT NULL DEFAULT 0,
    paper_score INTEGER,
    note TEXT NOT NULL DEFAULT '',
    -- 1 = submitted by the teacher closing the assignment, not by the student; re-opening puts it back to in progress
    auto_submitted INTEGER NOT NULL DEFAULT 0,
    -- The activity sections (parts) the student marked as done in this attempt, a JSON list of section ids.
    -- The answer page shows one part at a time; a part marked done can be read again but not changed.
    done_sections TEXT NOT NULL DEFAULT '[]',
    UNIQUE (assignment_id, student_id, attempt)
);

-- One answer per question. answer is JSON, like the question's answer key: a choice index,
-- true/false, text, or a list of texts (one per blank).
-- is_correct and points are set when submitted; both stay NULL for a short answer until
-- the teacher scores it. feedback is the teacher's remark on this answer (empty = none).
CREATE TABLE IF NOT EXISTS submission_answers (
    submission_id INTEGER NOT NULL REFERENCES submissions (id),
    question_id INTEGER NOT NULL REFERENCES questions (id),
    answer TEXT NOT NULL,
    is_correct INTEGER,
    points INTEGER,
    feedback TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (submission_id, question_id)
);

-- Game mode: when each question of an attempt was shown and answered. The server keeps the clock (shown_at and
-- answered_at are Unix seconds, with fractions), so a student can't stop the timer by reloading the page.
-- points are game points (speed and streak), only for the leaderboard: the score that counts is in
-- submission_answers like any sheet. correct = 1 when the answer was fully right; streak = right answers in a row.
CREATE TABLE IF NOT EXISTS game_answers (
    submission_id INTEGER NOT NULL REFERENCES submissions (id),
    question_id INTEGER NOT NULL REFERENCES questions (id),
    shown_at REAL NOT NULL,
    answered_at REAL,
    correct INTEGER NOT NULL DEFAULT 0,
    points INTEGER NOT NULL DEFAULT 0,
    streak INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (submission_id, question_id)
);

-- School-wide settings the admin can change (key -> value as text). A missing key means the
-- default, so the table can start empty.
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- The schedule generator (admin enters the data, the app builds the timetable, teachers see their own).
-- Days and periods are places (from 0) in the school's week, the same for every section: the setting schedule_week, or
-- domain/schedule_week.py DEFAULT_WEEK. Changing the week renumbers them (services/schedule.py set_week).
CREATE TABLE IF NOT EXISTS schedule_sections (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,   -- "12-STEM Ingenuity"
    grade TEXT NOT NULL DEFAULT '',
    room TEXT NOT NULL DEFAULT '',              -- the section's own room, so rooms never clash
    adviser TEXT NOT NULL DEFAULT '',
    strand TEXT NOT NULL DEFAULT ''             -- "HUMSS"; a day rule in the Excel file can name a strand
);

CREATE TABLE IF NOT EXISTS schedule_teachers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    user_id INTEGER REFERENCES users (id),      -- the MyGuro teacher account, so they can see their own schedule
    max_gap INTEGER,                            -- longest idle stretch in periods; NULL = the school's rule
    max_per_day INTEGER                         -- most periods a day; NULL = the school's rule
);

-- Periods a teacher cannot teach.
CREATE TABLE IF NOT EXISTS schedule_blocked (
    teacher_id INTEGER NOT NULL REFERENCES schedule_teachers (id),
    day INTEGER NOT NULL,
    period INTEGER NOT NULL,
    PRIMARY KEY (teacher_id, day, period)
);

-- Who teaches what to which section, and how many periods a week.
CREATE TABLE IF NOT EXISTS schedule_assignments (
    id INTEGER PRIMARY KEY,
    section_id INTEGER NOT NULL REFERENCES schedule_sections (id),
    subject TEXT NOT NULL,                      -- the short name, "PHILO"
    teacher_id INTEGER NOT NULL REFERENCES schedule_teachers (id),
    per_week INTEGER NOT NULL,
    days TEXT NOT NULL DEFAULT '',              -- "0,1,2" = Monday to Wednesday; '' = any day
    days_must INTEGER NOT NULL DEFAULT 1,       -- 1 = on no other day; 0 = those days first, then the others
    per_day INTEGER,                            -- sessions on each day it meets (2 a week at 2 a day = one day); NULL = any
    periods TEXT NOT NULL DEFAULT '',           -- "0,1" = only the first two periods of a day; '' = any period
    UNIQUE (section_id, subject)
);

-- The timetable that was built (or changed by hand): one row per taught period.
CREATE TABLE IF NOT EXISTS schedule_slots (
    section_id INTEGER NOT NULL REFERENCES schedule_sections (id),
    day INTEGER NOT NULL,
    period INTEGER NOT NULL,
    subject TEXT NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES schedule_teachers (id),
    PRIMARY KEY (section_id, day, period)
);

-- What the Word files of the schedule need: 'details' (the teachers' details, signatories and subject names, as JSON) and
-- 'letterhead' (a .docx with only the school's header and footer). Teachers are found by name, so a new import keeps them.
CREATE TABLE IF NOT EXISTS schedule_word (
    key TEXT PRIMARY KEY,
    content BLOB NOT NULL
);

-- The activity log: who did what, newest last. Nothing edits a row; the oldest are deleted when the
-- log passes MAX_LOG_ENTRIES (domain/log.py), so it cannot grow without end.
-- The names are copied in as they were at that time, and there are no foreign keys, so renaming
-- or deleting a person or an activity later never changes or loses its history.
CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL DEFAULT (datetime('now')),
    actor_id INTEGER,                  -- NULL for a failed login with a username nobody has
    actor_name TEXT NOT NULL,
    actor_username TEXT NOT NULL,
    actor_role TEXT NOT NULL,          -- "" for a failed login with an unknown username
    action TEXT NOT NULL,              -- a code, like 'assignment.opened'
    category TEXT NOT NULL,            -- see domain/log.py CATEGORIES
    target_type TEXT NOT NULL DEFAULT '',
    target_id INTEGER,
    target_name TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL,             -- one short sentence for people to read
    address TEXT NOT NULL DEFAULT '',  -- device address, sign-in actions only
    device TEXT NOT NULL DEFAULT ''    -- short device name ("Chrome on Windows"), sign-in actions only
);
CREATE INDEX IF NOT EXISTS activity_log_at ON activity_log (at);
CREATE INDEX IF NOT EXISTS activity_log_actor ON activity_log (actor_id, at);
CREATE INDEX IF NOT EXISTS activity_log_category ON activity_log (category, at);

-- Feedback: each teacher or student rates MyGuro from 1 to 5 on a few questions (domain/feedback.py).
-- One row per person per question; rating again replaces the row. The admin only reads totals, never
-- who gave what, and the activity log never records it.
CREATE TABLE IF NOT EXISTS feedback (
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, question)
);

-- A recovery code per person, so a forgotten password can be reset without the admin (domain/recovery.py).
-- Only a hash is kept: the code is shown once, when it is made. Making a new one replaces the old one.
-- Each use of the code takes one from uses_left; at 0 it no longer works.
CREATE TABLE IF NOT EXISTS recovery_codes (
    user_id INTEGER PRIMARY KEY REFERENCES users (id) ON DELETE CASCADE,
    code_hash TEXT NOT NULL,
    uses_left INTEGER NOT NULL DEFAULT 3,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Navigation chatbot (domain/chat.py): how many messages each teacher sent each school day, for the daily
-- limit. Counts only: the messages themselves are never kept.
CREATE TABLE IF NOT EXISTS chat_usage (
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

-- Settings that belong to one teacher (domain/shuffle.py): user_id + key -> value, like the school-wide
-- settings table. Written only by that teacher.
CREATE TABLE IF NOT EXISTS teacher_settings (
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (user_id, key)
);

-- Which browsers (devices) each person signed in from (domain/devices.py), to show when one device is used by
-- several accounts. device_key is a short hash of a random id the browser keeps in a cookie, never the id itself.
-- One row per device and person: how many times and when they last signed in from it.
CREATE TABLE IF NOT EXISTS device_logins (
    device_key TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    logins INTEGER NOT NULL DEFAULT 1,
    first_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_at TEXT NOT NULL DEFAULT (datetime('now')),
    device_name TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (device_key, user_id)
);

-- "Check with AI" (domain/ai_check.py): how many short answers each teacher sent to be checked each school
-- day, for the daily limit. Counts only: the answers themselves are never kept.
CREATE TABLE IF NOT EXISTS ai_check_usage (
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

-- Navigation chatbot history: each teacher's own questions and the replies, so the chat is still there on
-- the next page or the next login. Only that teacher can read or clear it; the admin has no way to read
-- it. Only the newest MAX_SAVED_MESSAGES per teacher are kept (domain/chat.py). Only the latest MAX_CONTEXT_MESSAGES go to the AI service.
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    sender TEXT NOT NULL CHECK (sender IN ('teacher', 'bot')),
    text TEXT NOT NULL,
    link_label TEXT,
    link_url TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS chat_messages_user ON chat_messages (user_id, id);

-- Holidays the admin adds on top of the national ones (domain/holidays.py works those out from the year):
-- a town's founding day, Eid'l Fitr, a day the school declares. One day can hold more than one.
CREATE TABLE IF NOT EXISTS local_holidays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',  -- the admin's optional note: what the day is about
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS local_holidays_day ON local_holidays (day);

-- School events on the calendar: an exam, a break, a window of days. They are not holidays, and they can run over
-- many days, so they have their own table. Loaded once from domain/deped_calendar.py; the admin can change them.
CREATE TABLE IF NOT EXISTS school_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_day TEXT NOT NULL,
    end_day TEXT NOT NULL,  -- the same as start_day for a one-day event
    name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS school_events_days ON school_events (start_day, end_day);

-- The bell: a short note for a person about something that happened (a teacher opened an activity...). Only the kind,
-- the activity and its title are kept; the sentence is made when it is read, in that person's language.
-- Not part of the activity log. Only the newest MAX_PER_USER of each person are kept (domain/notifications.py).
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    assignment_id INTEGER,
    title TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    read_at TEXT  -- NULL = not read yet
);
CREATE INDEX IF NOT EXISTS notifications_user ON notifications (user_id, id);

-- Time in / time out for teachers (beta, the admin turns it on). One row per time in: time_out stays NULL until the
-- teacher times out. A teacher can time in again after timing out, so a day can have many rows. day = the school
-- date of the time in. Times are UTC.
CREATE TABLE IF NOT EXISTS time_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    time_in TEXT NOT NULL,
    time_out TEXT
);
CREATE INDEX IF NOT EXISTS time_records_day ON time_records (day, teacher_id);
