# MyGuro

A Learning Management System (LMS) web app: teachers write learning activities with questions, students read them and answer online.

Built with Python (Flask), SQLite, vanilla JavaScript and Bootstrap 5.

## Features

- Names are **Last name, First name, Middle initial (optional)**, typed in three boxes and shown as "Bautista, Ana Marie J."; every list sorts by last name. Usernames are suggested as first letter + last name (abautista)

- One login page for admin, teachers and students (no sign-up; 5 wrong tries locks that device + username for 5 minutes; the login ends when the browser is closed)
- Default admin account `admin` / `admin`, created on first start — the password must be changed at first login
- Change password (forced while using a temporary password)
- Batch edit (Students page): tick students (kept across pages), a whole page, or all students matching the search and filters, then change their grade and/or section at once (keep as is, set, or no grade / no section)
- Teachers and Students pages (admin only), 20 per page with Prev / Next; search (name, username, section) and, on the Students page, the **Filters** panel (grade, section, status, recovery code) run on the server across all accounts: the admin makes every account — one account per student for the whole school. Students have an optional grade (Kinder, Grade 1–12) and section (empty for irregular students); the Students page filters by grade. **Import from Excel** (Students page): download the template (Last name and First name required; Middle initial, Username, Grade, Section, Password optional — or one Name column written "Bautista, Ana Marie, J"), check the file — a preview, or every problem with its row number — then import. All or nothing: a file with a bad row imports no one. Empty usernames are made from the name (with a number if taken), empty passwords are made, grades can be typed as "9". Afterwards download the login details (Excel) to give out Create with a temporary password (shown once, with a Copy button), search, rename, reset a password, deactivate or activate. Deactivated accounts can't log in; their classes are kept
- Gender (admin only, Male / Female): required when adding a teacher, student or supervisor and in the Excel import (a Gender column; M / F / Lalaki / Babae work too). Accounts made before it have none: the Students page has a Gender filter (Not set) and batch edit (**Edit details**) sets it for many students at once; editing an older account asks for it before saving; the admin dashboard counts the accounts still without one. **Update gender from Excel** (Students page) sets it from a class list (a name column and a Gender column; students are found by name, nobody is added; check first, then update). The class gradebook (page, Excel and PDF) lists Male A to Z, then Female, then students with no gender set, each group under its own label. Plan items 67 to 69 in `docs/myguro/plan.md`
- Terms (admin, System settings → Terms; DepEd's three terms of 2026-2027 are filled in): work given to a class goes into the term of that day (the teacher can move it in the Assign window), and a **Term** filter on the gradebook (and its Excel / PDF), the Activities list, the student's My activities and Record shows one term or the whole year; the attendance export can pick a term's days. Plan item 70 in `docs/myguro/plan.md`
- Supervisors (admin makes them on the Supervisors page, like teachers): read-only accounts that see only the **Activity log** (`/log`, the admin can open it too): who logged in (also wrong passwords and lockouts) and who changed what — accounts, classes, activities, giving and checking, students' submits, settings — newest first, with search, filters (role, category, dates), one person's entries by tapping a name, and paging. Written in the same transaction as each change; never holds a password; nothing can edit or delete an entry
- Settings (admin): one school-wide switch saved in the database — show grades from highest to lowest (Grade 12 first, the default) or lowest to highest (Kinder first) in every grade dropdown. Grades the school doesn't use can be turned off: they leave the dropdowns and can't be given to a student (students who have one keep it, and the Students filter still lists it so they can be moved)
- Support link (admin, Settings): an optional "Support MyGuro" note in the footer; its button opens a window listing the ways to give (a Ko-fi link and/or a GCash number with a Copy button; more can be added), for admin and teachers, never for students. Off by default; the admin sets the link, message and button text and turns it on or off; the admin can also make the window open by itself for teachers (never, once per login, once a day, or on every page; off by default)
- GuroBot, the navigation chatbot (admin turns it on in Settings, off by default; teachers only): a chat bubble at the bottom right of every page where a teacher types which page they need, or asks how to do something, and gets a button to the page or the written steps (26 guides: classes, students, writing and importing activities, question types, giving, due dates, tries, open or close, checking, results, gradebook, attendance, print, delete or restore, password, recovery code, school year, display, feedback). The steps are written by hand in `domain/chat_guides.py` (update them when a button is renamed); the AI only picks which guide fits. It can only open pages from a fixed list (`domain/chat.py`): it reads and changes no data, and no names or student data are sent to the AI service. Uses Google Gemini: needs the environment variable `GEMINI_API_KEY` on the server (on your own computer run `./set-gemini-key.sh` once; `run.sh` reads the saved key) (optional `GEMINI_MODEL` to change the model) (without it the bubble answers that it is not available); at most 300 characters a message and 50 messages a day per teacher; each teacher's own chat is saved so it is still there on the next page or login (only that teacher can read it; a trash button clears it), a chat holds 5 questions, then it is full: the box is turned off and the teacher must delete it (trash button, or the button in the notice) to start a new one. The earlier questions of the chat and the titles of the replies go to the AI service with a new question, so it can follow up. Design: `docs/myguro/navigation-chatbot-design.md`
- Check with AI (**beta**; teacher, checking page; the admin turns it on in System settings, off by default): a button under a student's short answer asks Google Gemini (same key as GuroBot) for a suggested score and a short explanation, using the question, the optional guide for checking, the points and the answer, never the student's name. It only suggests: **Use N points** types the number in the box and the teacher still saves. 100 a day per teacher; the log says it was used, never the answer. Plan item 59 in `docs/myguro/plan.md`
- Shuffled questions and choices (beta, per teacher, off by default; teacher Settings → Teaching): each student gets the questions of every part and the choices of multiple choice questions in their own order, the same every time they open the sheet and shuffled again on a try again. The order is worked out from a seed, never stored; answers are still saved and graded in the teacher's own order, so results and exports do not change. Plan item 60 in `docs/myguro/plan.md`
- Game mode (teacher, activity editor → **Play as** → Game, 10 / 20 / 30 / 60 seconds per question; not with short answers): students play the sheet one question at a time on `/play/<id>` with a timer kept by the server, see right or wrong and the right answer after each, and earn game points for speed and streaks; at the end they see their place and the top 5. The score that counts is the normal one (right answers only), so results, the gradebook and exports are unchanged. The teacher opens **Leaderboard** from the results page to show the ranking on a projector (refreshes every 5 s). Plan item 72 in `docs/myguro/plan.md`
- Check by question (teacher, results page → **Check by question**): one question for the whole class. Identification and fill in the blank answers without full points are grouped by the same answer, so one score goes to everyone who wrote it; **Close to the key** marks spelling slips ("Bhuddhism"), "SPIRIT/SOUL" and the first words of the key ("Thales"). Short answers are one row per student with points and a remark; **Check with an AI tool** copies the answers (no names) for your own Claude, ChatGPT or Gemini chat, and pasting its reply back fills in the points to review. Nothing is saved until Save scores. Plan item 73 in `docs/myguro/plan.md`
- Shared devices (Log page, supervisor and admin): the browser keeps a random id in the cookie `myguro-device` at login (only a short hash of it is stored), and the log lists any device that two or more accounts signed in from, with how many times each. A pointer, not proof (a private tab looks like a new device); the admin's own account is not counted. Plan item 62 in `docs/myguro/plan.md`
- My record (student, **Record** tab): the student's own gradebook — overall average, activities done and late, then a card per teacher and subject with a row per activity and its average. Only scores the teacher has released are shown or counted. Plan item 63 in `docs/myguro/plan.md`
- Students tab and student record (teacher, **Students** tab; Schedule and Calendar moved to the account menu for every role): the teacher's students of the school year (their classes and the individual students group), with a name search and a Filters dropdown (class, grade, section, status); tapping one opens their record — every activity this teacher gave them, a card per class with its average, scores released or not, and links to the checking page. Also opened from a name in the class gradebook, **Open record** in a class's student window and the quick jump. Plan item 64 in `docs/myguro/plan.md`, design `docs/myguro/student-record-design.md`
- Save & next (teacher, activity editor's bottom bar): saves the sheet and opens the next activity of the same subject, in the Activities list order. Plan item 66 in `docs/myguro/plan.md`
- One part per page (student answer page): each activity section is its own page, with the reading before it; the student marks a part as done to go on, and a part done can be read again but not changed (until a try again). The last part has Submit. Plan item 71 in `docs/myguro/plan.md`
- Late after a re-open: once the teacher closes an activity and re-opens it, every submission after the re-open is marked Late (due date or not); work submitted before the close keeps its status. The teacher is asked before re-opening; students are warned on the answer page, in the Submit window, with a badge on My activities and the dashboard, and in the bell's note, so they hand work in on time next time. Plan item 65 in `docs/myguro/plan.md`
- Logo: a graduation cap over a big "G", the word "Guro" and a small "my" at the top right, all in Roboto (the letters are drawn as paths, so it looks the same without the font). `myguro/templates/_logo.html` is the inline logo (it takes the text colour, so it is white on the green bar); `myguro/static/img/` has `logo.svg` (the full logo), adaptive `favicon.svg` and `mark.svg` (the G with its cap), `logo-black.png` / `logo-white.png` (the faint logo in the page background), `mark-black.png` / `mark-white.png`, and dark-tile PNG and ICO icons for phones and old browsers, shown in the top bar and on the login page
- Buttons keep colours by meaning (green save/create, blue assign/open, red delete, gray cancel) and show a small icon before the text (Bootstrap Icons, from a CDN)
- Language setting: English or Tagalog (the wording is Taglish: Tagalog with the everyday English words kept), chosen from the navbar, the Display page or the login pages and kept in a cookie in the browser (`myguro-lang`). Every page and the server's messages are translated (GuroBot's written guides are not yet); text is keyed by its English sentence (`_()` in templates, `t()` in JavaScript, the Taglish in `myguro/i18n/tl.py`) and a missing entry shows English. Design: `docs/myguro/i18n-design.md`
- Every page has a small footer: "MyGuro is a free, non-profit tool for schools." and a theme button (Auto follows the device, Light, Dark; remembered in the browser)
- Dashboard: admin sees totals (teachers, classes, students, activities); teachers see their students, activities, answers submitted, and their classes; students see their classes and teachers
- Classes (teacher): create classes (name + optional subject), edit them
- Students in a class (teacher): search the school's student list (filter by grade and section) and add them one by one or a whole section with "Add all", search the class, remove a student from the class (account kept). Several teachers add the same student account to their own classes
- Learning activity sheets (teacher, Activities tab): start a sheet with a title and optional subject, then build it section by section (like the LAS parts I–XI). Each section is either **text** (a title + description, for reading) or an **activity** (a title + directions + questions). Question types: multiple choice, true or false, identification (several accepted answers, separated by /), fill in the blank (`___` marks each blank), each with its answer key; and short answer (a short essay the teacher scores, default 5 points, with an optional guide for checking only the teacher sees). Each question has points. Reorder and delete sections and questions, save (Ctrl+S; the page warns about unsaved changes), preview it as students will see it (no answers), delete a sheet. A sheet belongs to the teacher, so it can later be given to several classes
- Assign (teacher): from the activity editor, give a sheet to one or more classes — to everyone in the class (also students added later) or to selected students — with an optional due date. Late work will still be accepted, marked late. Or give it to individual students who are not in any of the teacher's classes: pick them from a search of the whole school (grade and section filters), with their own due date; results and exports work the same and show the group as "Individual students". An activity must also be **published** (Publish button in the editor) before students see it; Unpublish hides it again from students (their answers and scores are kept, and the teacher still sees the results). New, copied and imported sheets start unpublished. Deleting an activity nobody has been given erases it; deleting one that was given to students archives it: students lose access, their work is kept, and the teacher can restore it from **Deleted** on the Activities page (it comes back unpublished) The class page lists its activities; sheets show Assigned or Draft
- Students: My activities (To do / Submitted, with due dates, overdue and late), answer page for all question types (answers save automatically a few seconds after each change, and a Save progress button saves right away), submit and see the score right away — short answers wait for the teacher. The teacher sets how many submissions are allowed per activity (1–10 or unlimited); with tries left, Try again starts a new attempt with the last answers, and the latest submission counts. Checking: identification and fill in the blank ignore capitals and extra spaces; fill in the blank gives part of the points per right blank. Once a student submits, the teacher can no longer edit that sheet
- Results (teacher): per class and activity — submitted / not started / late / average / points to check, and a table of every student with their score and a score per activity section (e.g. pre-test vs post-test), with search and filters. Tap a student to open a page with their answers next to the answer key (with Save & next student, so the teacher can check the whole class one after another), score short answers, change any question's points (e.g. accept another spelling), look at earlier attempts, or give them another try. For a student who answered on paper, enter a paper score (the total, optional late and note); it counts like a submission and can be edited or removed. After a paper score the student can't answer online unless the teacher gives them another try A student who is absent can be excluded from one activity with the Exclude button on their row (they no longer see it, and are left out of the totals and the average); Add back restores it with their saved answers. A student who already submitted can't be excluded
- Export results to Excel or PDF from the results page: summary and one row per student with status, submitted time, score, percent and a score per activity section (Excel for computing grades, PDF to print or send)
- Calendar (admin, teachers, students): a month view of the Philippine holidays — regular holidays, special non-working and working days, worked out from the year (Holy Week follows Easter; National Heroes Day is the last Monday of August). The admin adds, edits and removes **local holidays** (a town fiesta, Eid'l Fitr and other days announced each year) with the Add local holiday button. Design: `docs/myguro/holiday-calendar-design.md`
- Schedule import (admin, Schedule page, **Import from Excel**, beta): download the blank form, fill in the teaching load, sections, teacher limits and section rules, then **Check file** (a preview, or the problems by sheet and row) and **Import and build**. It replaces everything on the page. **Current data** downloads the same form filled in, to edit and import again (hand swaps are not in it). Section rules put a subject on certain days: Must (no other day) or Prefer (those days first). The Class hours sheet sets the school days and periods; without rows, the ones on the page stay
- The parts of the Schedule page open and close from their titles, or all at once with **Close all**; the browser remembers which are closed
- Days and class hours (admin, Schedule page, **5. Days and class hours**): tick the school days (Monday to Sunday), and write when the day starts and the minutes per subject; the times are computed. Each line is a subject or a break time with its own minutes, and can be added or deleted (a break also moves up and down). They are the same for every section. Classes, teacher limits and subject rules on a kept day or period move with it; classes on a removed one leave the timetable after a confirmation and are listed as not placed
- Periods that were not placed (admin, Schedule page, **Timetable**, a section): they are listed above the table; tap one, then a free period to put it there by hand. **Side by side** lists them too, above each table
- Teachers and sections (admin, Schedule page): each list shows only the name, the number of subjects and the hours a week, with **Too many** in red when a load does not fit. Tap a teacher or a section to add, change or remove its subjects in a small window (the rest is under **Teacher limits and account**, or **Grade, room and adviser**); in a teacher's window, a subject that another teacher has can be moved after a confirmation
- No gaps for students (admin, Schedule page, **Rules**, on by default): a section never has a free period between two lessons. A build tries up to 20 times and is refused when it finds none (the old timetable stays); a swap that would leave a gap is refused too
- Sessions a day of a subject (admin, Schedule page, **Subjects of a section**): 2 a week with 2 a day puts both on one day, back to back when possible; 4 a week with 2 a day uses two days. Leave it at **Any** to spread the subject over the week. The Excel form has it as the last column of Teaching load (older forms without it still import)
- Days of a subject (admin, Schedule page, **Subjects of a section**): tick the days in the subject's **Days** list (never on another day, unless **Other days too, if needed** is ticked); none = any day. The **Periods** list does the same for the periods of a day
- View all timetables (admin, Schedule page, **Show** → **All sections** or **All teachers**): every timetable one under the other, to look over; **Open** goes to one to swap its periods
- Two timetables side by side (admin, Schedule page, **Side by side**): tap a period in each (sections or teachers) and they trade times; if the section already has a class at the new time, the two trade places. Subjects, teachers and sessions a week stay the same. Clashes show in red and must be fixed before **Save**; **Undo** takes back the last change
- Schedule as Word files (admin, Schedule page, **Download as Word**): the teachers' program (a page per teacher) and the class program (a page per section), for all or one. Upload the school's letterhead (any .docx; only its header and footer are kept) and the details form (Excel: positions, signatories, the term, subject names) once; neither changes the timetable. What is missing is a gray [placeholder], and the photo is a placeholder picture. Minutes are added up from the length of each period
- School events on the Calendar: the DepEd school calendar for SY 2026-2027 (DepEd Order No. 09, s. 2026, Annex B) is loaded once; everyone sees it, and the admin adds, edits and removes events

### Planned

Matching type, tables in text sections, import from Word, export results.

## Getting started

Requires Python 3.10+.

```bash
./run.sh          # http://127.0.0.1:5000
./run.sh lan      # also reachable from other devices on the same Wi-Fi
```

Log in with `admin` / `admin` and set a new password.

### Sample data

```bash
.venv/bin/flask --app app seed
.venv/bin/flask --app app seed-demo   # optional: a sample class with answers, scores and remarks (needs seed first)
```

Adds 6 sample teachers (e.g. `ecruz`) and 48 sample students: Grades 9 to 12, two sections each, 6 students per section (e.g. `jdelacruz01`, Grade 9 - Rizal). All sample accounts use the password `1234`. They can log in right away. Safe to run again: existing usernames are skipped.

## Backups (admin)

All the school's data is one file, `instance/myguro.db`. Back it up often.

- **Download backup** on the admin's Dashboard: a complete, consistent copy as one file, taken even while the app is
  being used. The card says "Last backup: 3 days ago" and turns yellow when the last backup is more than 7 days old or
  there never was one. The download is written in the activity log. Keep the files somewhere other than the host.
- **Console:** `flask --app app backup [--keep 14] [--to FOLDER]` writes a copy to `instance/backups/` and deletes
  the oldest ones.
- **Restore:** stop using the site, keep the current file under another name, upload the backup as
  `instance/myguro.db`, then reload the app. The file holds password hashes, so keep it private.

## Code structure

```
app.py                  entry point (flask --app app ...): app = create_app()
myguro/
  __init__.py           create_app(): config, database, blueprints, CLI commands
  config.py             database path, secret key, school time zone
  errors.py             ValidationError / NotFoundError / ... -> JSON {"error": ...}
  database.py           connection per request, init-db, default admin
  migrations.py         upgrading databases made by older versions
  schema.sql            the tables
  seed.py               flask --app app seed (sample accounts)
  seed_demo.py          flask --app app seed-demo (sample class, answers, remarks)
  exports.py            results to Excel / PDF
  schedule_docx.py      the schedule's Word files (data from services/schedule_word.py)
  schedule_excel.py     the schedule's Excel form: reading it and making it (rules in domain/schedule_import.py)
  imports.py            reading students from an Excel file, and its template
  docx_files.py         reading an activity sheet from a Word file into lines, and the Word template
  domain/               rules with no Flask or SQL: cleaning input, sheets and questions,
                        checking answers, adding up scores, due dates and tries
  repositories/         all SQL, one class per kind of data (users, classes, activities,
                        assignments, submissions); they never commit
  services/             use cases, one class per area (auth, accounts, classes, activities,
                        assignments, student work, results, dashboard); they commit
  web/                  Flask blueprints, one per area (pages + JSON API), login/role checks
  templates/, static/, fonts/
tests/                  pytest suite
```

Each layer only uses the ones below it: web → services → repositories / domain.
A route reads the request, calls a service, and returns JSON; a service raises
`ValidationError("...")` (or `NotFoundError`, ...) and the error becomes `{"error": "..."}`
with the right status, with nothing saved.

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt   # once
.venv/bin/pytest
```

Every test starts from a fresh throwaway database with the sample accounts.

