from werkzeug.security import generate_password_hash

from myguro.domain.accounts import (
    ACCOUNT_ROLES, GENDERS, MAX_SECTION_LENGTH, check_new_account_password, clean_gender, clean_grade_section,
    clean_middle_initial, clean_person_name, clean_username, display_name, gender_from_text, grade_from_text,
    make_temp_password, name_from_request, name_key, split_full_name, suggest_username,
)
from myguro.domain.text import clean_name, like_pattern, plural
from myguro.errors import NotFoundError, ValidationError
from myguro.services.base import Service
from myguro.services.presenters import user_json
from myguro.services.settings import SettingsService


DEFAULT_PER_PAGE = 20
MAX_BATCH = 1000
MAX_PER_PAGE = 100

# What the import sends back for each student
IMPORT_FIELDS = ("row", "name", "last_name", "first_name", "middle_initial", "gender", "username", "grade", "section")
# Fields of an account edit (the Save changes form). Gender is required when any of them is sent, so an account
# from before gender was asked for gets one the next time the admin edits it.
DETAIL_FIELDS = ("last_name", "first_name", "middle_initial", "name", "grade", "section", "gender")
GENDER_LABELS = {"male": "Male", "female": "Female"}


class AccountService(Service):
    """The admin's work on teacher and student accounts (there is no sign-up)."""

    def account_json(self, row):
        """user_json plus the role, how many classes the teacher teaches or the student is in, and
        whether the person has a usable recovery code (never the code itself)."""
        return {**user_json(row), "last_login_at": row["last_login_at"], "role": row["role"], "classes": self.users.count_classes(row),
                "has_recovery_code": self.users.has_recovery_code(row["id"])}

    @staticmethod
    def filters(query="", grade=None, section="", status=None, recovery=None, gender=None):
        """The search and the advanced filters (grade, section, status, recovery, gender) as the
        arguments the repository takes after the role: (pattern, grade, section_pattern,
        status, recovery, gender)."""
        pattern = like_pattern(clean_name(query))
        section = clean_name(section)
        return pattern, grade, like_pattern(section) if section else None, status, recovery, gender

    def list(self, role, query="", grade=None, page=1, per_page=DEFAULT_PER_PAGE, section="",
             status=None, recovery=None, sort="name", gender=None):
        """One page of teachers or students, searched (name, username, section) and filtered by
        grade (None = all, "" = no grade), section, status (active, pending, deactivated) and gender (male, female,
        none = not set). A page past the end shows the last page."""
        if role not in ACCOUNT_ROLES:
            raise ValidationError("Unknown role.")
        if sort not in self.users.SORT_ORDER:
            raise ValidationError("Unknown sort.")
        per_page = max(1, min(per_page, MAX_PER_PAGE))
        search = self.filters(query, grade, section, status, recovery, gender)
        total = self.users.count_matching(role, *search)
        pages = max(1, -(-total // per_page))  # rounded up
        page = max(1, min(page, pages))
        rows = self.users.search(role, *search, limit=per_page, offset=(page - 1) * per_page, sort=sort)
        return {
            "users": [self.account_json(row) for row in rows],
            "page": page,
            "pages": pages,
            "per_page": per_page,
            "total": total,  # matching the search / filter
            "all_count": self.users.count(role),
            "active_count": self.users.count(role, active_only=True),
        }

    def create(self, data):
        """Create a teacher or student. Returns (account, temporary password): the password is
        shown once so the admin can give it; they must change it on first login."""
        role = data.get("role", "teacher")
        if role not in ACCOUNT_ROLES:
            raise ValidationError("Unknown role.")
        names = name_from_request(data)
        gender = clean_gender(data.get("gender"))
        grade, section = "", ""
        if role == "student":
            grade, section = self.grade_section(data)
        username = clean_username(data.get("username"))
        password = check_new_account_password(str(data.get("password", "")) or make_temp_password())
        if self.users.username_taken(username):
            raise ValidationError(f"The username \"{username}\" is already taken.")
        # A new student starts disabled: the admin enables the account first.
        user_id = self.users.create(names, username, generate_password_hash(password), role, grade, section,
                                    active=role != "student", gender=gender)
        created = self.users.get(user_id)
        self.log("account.created", "accounts", f"Created {role} account {created['name']}.",
                 ("user", user_id, created["name"]))
        self.commit()
        return self.account_json(created), password

    def update(self, user_id, data):
        """Edit a teacher or student: last_name / first_name / middle_initial (or name), gender, grade +
        section (students), active, reset_password (with an optional password; empty = make one).
        An edit of the details (any of DETAIL_FIELDS) must leave the account with a gender: refused with
        "Choose a gender." for an older account that has none and none sent. Resetting the password or
        deactivating does not ask for it. Returns (account, new temporary password or None)."""
        account = self.users.get_account(user_id)
        if account is None:
            raise NotFoundError("Account not found.")
        new_password = None
        if data.get("reset_password"):
            new_password = check_new_account_password(str(data.get("password") or "")) \
                if data.get("password") else make_temp_password()
        if any(key in data for key in DETAIL_FIELDS):
            self.users.set_gender(user_id, clean_gender(data.get("gender", account["gender"])))
        if any(key in data for key in ("last_name", "first_name", "middle_initial", "name")):
            current = (account["last_name"], account["first_name"], account["middle_initial"])
            self.users.set_names(user_id, name_from_request(data, current))
        if account["role"] == "student" and ("grade" in data or "section" in data):
            merged = {"grade": account["grade"], "section": account["section"], **data}
            self.users.set_grade_section(user_id, *self.grade_section(merged, user_id))
        if "active" in data:
            self.users.set_active(user_id, bool(data["active"]))
        if new_password:
            self.set_temp_password(user_id, new_password)
        self.log_changes(account, self.users.get_account(user_id), new_password is not None)
        self.commit()
        return self.account_json(self.users.get_account(user_id)), new_password

    def log_changes(self, before, after, password_reset):
        """One activity log entry for each kind of change an edit made (nothing if it changed nothing).
        The new password is never written down."""
        target = ("user", after["id"], after["name"])
        if before["name"] != after["name"]:
            self.log("account.renamed", "accounts", f"Renamed {before['name']} to {after['name']}.", target)
        if before["gender"] != after["gender"]:
            self.log("account.edited", "accounts",
                     f"Changed the gender of {after['name']} to {GENDER_LABELS[after['gender']]}.", target)
        if (before["grade"], before["section"]) != (after["grade"], after["section"]):
            self.log("account.edited", "accounts", f"Changed the grade and section of {after['name']} to "
                     f"{' - '.join(filter(None, [after['grade'], after['section']])) or 'none'}.", target)
        if bool(before["active"]) != bool(after["active"]):
            enabled = bool(after["active"])
            self.log("account.activated" if enabled else "account.deactivated", "accounts",
                     f"{'Enabled' if enabled else 'Deactivated'} the account of {after['name']}.", target)
        if password_reset:
            self.log("account.password_reset", "accounts", f"Reset the password of {after['name']}.", target)

    def batch_update(self, data):
        """Change grade, section and/or gender of many students at once. Students are user_ids, or
        match = {q, grade, section, status, recovery, gender} for every student matching that search (all pages).
        A field not sent is kept; grade "" = no grade, section "" = no section (irregular); gender must be male or
        female (it can't be taken away). Returns how many students were changed."""
        ids = self.batch_ids(data, "change")
        if "grade" not in data and "section" not in data and "gender" not in data:
            raise ValidationError("Choose a grade, section or gender to change.")
        gender = clean_gender(data["gender"]) if "gender" in data else None

        grade = section = None
        if "grade" in data:
            grade = clean_grade_section({"grade": data["grade"]})[0]
            self.check_grade_enabled(grade)
        if "section" in data:
            section = clean_grade_section({"section": data["section"]})[1]
            if section:
                section = self.users.section_spelling(section) or section
        if grade is not None:
            self.users.set_grade_many(ids, grade)
        if section is not None:
            self.users.set_section_many(ids, section)
        if gender is not None:
            self.users.set_gender_many(ids, gender)
        changed = [label for label, value in (("grade", grade), ("section", section), ("gender", gender))
                   if value is not None]
        self.log("account.batch_edited", "accounts",
                 f"Changed the {' and '.join(changed)} of {plural(len(ids), 'student')}.", ("user", None, ""))
        self.commit()
        return len(ids)

    def batch_activate(self, data):
        """Enable many students at once (same selection as batch_update). Students already
        active are skipped. Returns {activated, skipped}."""
        ids = self.batch_ids(data, "activate")
        inactive = self.users.inactive_ids(ids)
        if inactive:
            self.users.activate_many(inactive)
            self.log("account.batch_activated", "accounts", f"Enabled {plural(len(inactive), 'student')}.",
                     ("user", None, ""))
            self.commit()
        return {"activated": len(inactive), "skipped": len(ids) - len(inactive)}

    def batch_delete(self, data):
        """Delete many students at once (same selection as batch_update). Only fresh students,
        never activated, can be deleted: an activated one is skipped even if deactivated now.
        Returns {deleted, skipped}."""
        ids = self.batch_ids(data, "delete")
        fresh = self.users.fresh_student_ids(ids)
        if fresh:
            self.users.delete_students(fresh)
            self.log("account.batch_deleted", "accounts", f"Deleted {plural(len(fresh), 'student')}.",
                     ("user", None, ""))
            self.commit()
        return {"deleted": len(fresh), "skipped": len(ids) - len(fresh)}

    def batch_reset_passwords(self, data):
        """Make a new temporary password for many students at once (same selection as batch_update), for
        when the first ones were not downloaded. Their old passwords stop working and each student must
        choose their own at the next login. Returns {students: [{id, name, username, grade, section,
        password}]}: the passwords are shown once, so they are never written to the log."""
        ids = self.batch_ids(data, "regenerate")
        students = []
        for user_id in ids:
            account = self.users.get_account(user_id)
            password = make_temp_password()
            self.set_temp_password(user_id, password)
            students.append({"id": user_id, "name": account["name"], "username": account["username"],
                             "grade": account["grade"], "section": account["section"], "password": password})
        students.sort(key=lambda student: student["name"].lower())
        self.log("account.batch_passwords_reset", "accounts",
                 f"Made new passwords for {plural(len(students), 'student')}.", ("user", None, ""))
        self.commit()
        return {"students": students}

    def clean_login_details(self, data):
        """The students posted for the login details file: [{name, username, password, grade, section}] as
        text. Nothing is read from or written to the database, and the passwords are not kept."""
        students = data.get("students")
        if not isinstance(students, list) or not students:
            raise ValidationError("There are no login details to download.")
        if len(students) > MAX_BATCH:
            raise ValidationError(f"Download at most {MAX_BATCH} students at a time.")
        cleaned = []
        for student in students:
            if not isinstance(student, dict):
                raise ValidationError("The login details are not valid.")
            cleaned.append({key: str(student.get(key) or "") for key in ("name", "username", "password", "grade", "section")})
        return cleaned

    def batch_ids(self, data, verb):
        """The students a batch request is about: user_ids, or match = {q, grade, section, status}
        for every student matching that search (all pages)."""
        if "match" in data and isinstance(data["match"], dict):
            match = data["match"]
            search = self.filters(match.get("q"), match.get("grade"), match.get("section"),
                                  match.get("status"), match.get("recovery"), match.get("gender"))
            ids = self.users.matching_ids("student", *search)
        else:
            ids = data.get("user_ids")
            if not isinstance(ids, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids):
                ids = []
        ids = sorted(set(ids))
        if not ids:
            raise ValidationError("Choose at least one student.")
        if len(ids) > MAX_BATCH:
            raise ValidationError(f"{verb.capitalize()} at most {MAX_BATCH} students at a time.")
        if self.users.count_students(ids) != len(ids):
            raise ValidationError(f"Only students can be {verb}d here.")
        return ids

    def set_temp_password(self, user_id, temp_password):
        self.users.set_password(user_id, generate_password_hash(temp_password), must_change_password=True)

    def grade_section(self, data, student_id=None):
        """(grade, section). A section typed in other capitals than an existing one ("rizal" when
        "Rizal" exists) takes the existing spelling, so the same section isn't listed twice."""
        grade, section = clean_grade_section(data)
        current = self.users.get_account(student_id)["grade"] if student_id else ""
        self.check_grade_enabled(grade, current)
        if section:
            section = self.users.section_spelling(section, student_id) or section
        return grade, section

    def check_grade_enabled(self, grade, current=""):
        """A disabled grade can't be given to anyone, except a student who already has it."""
        if grade and grade != current and grade in SettingsService(self.db).disabled_grades():
            raise ValidationError(f"{grade} is disabled. Choose another grade (Settings page).")

    def import_students(self, rows, dry_run):
        """Create student accounts from spreadsheet rows [(row number, {name, username, grade,
        section, password})]. All or nothing: with any bad row, no one is created and every
        problem is listed with its row number. dry_run only checks (the preview).
        A row whose name, grade and section match a student who already exists is skipped (so
        uploading the same file again creates no one) and listed in "existing".

        Returns {imported, students, existing, errors}. After a real import each student has their
        password (the one given, or a temporary one): it is shown once, like adding by hand."""
        errors, students, existing = [], [], []
        known = self.users.student_usernames_by_identity()
        given_usernames = {}  # username typed in the file -> first row with it
        sections = {}  # section in any capitals -> how it is spelled (school first, then this file)

        for number, record in rows:
            try:
                student = self.clean_import_row(number, record, given_usernames, sections, known)
                (existing if student.get("exists") else students).append(student)
            except ValidationError as problem:
                errors.append({"row": number, "message": problem.message})
        if errors:
            return {"imported": False, "students": [], "existing": [], "errors": errors}

        # Usernames left empty: made from the name, avoiding every username already taken
        # (in the school, or typed or made earlier in this file).
        used = set(given_usernames)
        for student in students:
            if not student["username"]:
                student["username"] = self.free_username(student["first_name"], student["last_name"], used)
            used.add(student["username"])

        skipped = [{key: student[key] for key in IMPORT_FIELDS} for student in existing]
        if dry_run:
            return {"imported": False, "errors": [], "existing": skipped, "students": [
                {key: student[key] for key in IMPORT_FIELDS} | {"password_given": bool(student["password"])}
                for student in students]}
        if not students:
            return {"imported": False, "errors": [], "existing": skipped, "students": []}

        created = []
        for student in students:
            password = student["password"] or make_temp_password()
            names = (student["last_name"], student["first_name"], student["middle_initial"])
            user_id = self.users.create(names, student["username"], generate_password_hash(password),
                                        "student", student["grade"], student["section"], active=False,
                                        gender=student["gender"])
            created.append({key: student[key] for key in IMPORT_FIELDS}
                           | {"id": user_id, "password": password, "password_given": bool(student["password"])})
        self.log("account.imported", "accounts", f"Imported {plural(len(created), 'student')} from a file.",
                 ("user", None, ""))
        self.commit()
        return {"imported": True, "errors": [], "existing": skipped, "students": created}

    def clean_import_row(self, number, record, given_usernames, sections, known=None):
        """One spreadsheet row checked with the same rules as adding a student by hand.
        known = {(last, first, middle, grade, section) in lowercase: username} of the students who
        exist: a row matching one comes back with "exists" set and the existing username, and is
        not checked further.
        The name comes from Last name / First name / Middle initial columns, or one Name column
        written "Last, First" (with an optional ", M" or " M.")."""
        if record.get("last_name") or record.get("first_name") or not record.get("name"):
            last, first, middle = clean_person_name(record.get("last_name"), record.get("first_name"),
                                                    clean_middle_initial(record.get("middle_initial")))
        else:
            last, first, middle = split_full_name(record["name"])
        grade = grade_from_text(record["grade"])
        self.check_grade_enabled(grade)
        section = clean_name(record["section"])
        if len(section) > MAX_SECTION_LENGTH:
            raise ValidationError(f"Section can be at most {MAX_SECTION_LENGTH} characters.")
        if section:
            key = section.casefold()
            if key not in sections:
                sections[key] = self.users.section_spelling(section) or section
            section = sections[key]

        identity = tuple(part.casefold() for part in (last, first, middle, grade, section))
        if known and identity in known:
            return {"row": number, "name": display_name(last, first, middle), "last_name": last,
                    "first_name": first, "middle_initial": middle, "username": known[identity],
                    "grade": grade, "section": section, "gender": "", "exists": True}

        gender = gender_from_text(record.get("gender"))
        username = ""
        if record["username"]:
            username = clean_username(record["username"])
            if self.users.username_taken(username):
                raise ValidationError(f"The username \"{username}\" is already taken.")
            if username in given_usernames:
                raise ValidationError(f"The username \"{username}\" is used twice in the file "
                                      f"(rows {given_usernames[username]} and {number}).")
            given_usernames[username] = number
        password = str(record["password"])
        if password:
            check_new_account_password(password)
        return {"row": number, "name": display_name(last, first, middle), "last_name": last, "first_name": first,
                "middle_initial": middle, "gender": gender, "username": username, "grade": grade,
                "section": section, "password": password}

    def import_genders(self, rows, dry_run):
        """Set the gender of existing students from a class list: rows [(row number, {name, last_name, first_name,
        middle_initial, gender})] from read_gender_rows. Each row is matched to one student by the whole name
        ("Last, First M.", ignoring capitals, dots and commas), else by last + first name (a list without the
        middle initial). A row that matches no student, or two students with the same name, is listed and
        skipped; the admin sets those by hand. A row without a name or a gender, or a second row for the same
        student, is a problem: with any problem nothing is changed (all or nothing, like the student import).
        dry_run only checks (the preview).

        Returns {updated, changes, unchanged, not_found, same_name, errors}: changes are the students whose gender
        will change (or changed), with the gender they had ("" = not set) and the new one."""
        by_name, by_last_first = {}, {}
        for student in self.users.students_for_matching():
            by_name.setdefault(name_key(student["name"]), []).append(student)
            by_last_first.setdefault(name_key(f"{student['last_name']} {student['first_name']}"), []).append(student)

        errors, changes, unchanged, not_found, same_name = [], [], [], [], []
        first_row = {}  # student id -> the row that matched them first
        for number, record in rows:
            try:
                name, gender = self.clean_gender_row(record)
            except ValidationError as problem:
                errors.append({"row": number, "message": problem.message})
                continue
            matches = by_name.get(name_key(name)) or self.match_last_first(name, by_last_first)
            if not matches:
                not_found.append({"row": number, "name": name})
                continue
            if len(matches) > 1:
                same_name.append({"row": number, "name": name})
                continue
            student = matches[0]
            if student["id"] in first_row:
                errors.append({"row": number, "message": f"The same student as row {first_row[student['id']]}."})
                continue
            first_row[student["id"]] = number
            item = {"row": number, "id": student["id"], "name": student["name"], "username": student["username"],
                    "grade": student["grade"], "section": student["section"], "was": student["gender"],
                    "gender": gender}
            (unchanged if student["gender"] == gender else changes).append(item)

        if errors:
            return {"updated": False, "changes": [], "unchanged": 0, "not_found": [], "same_name": [],
                    "errors": errors}
        result = {"updated": False, "changes": changes, "unchanged": len(unchanged), "not_found": not_found,
                  "same_name": same_name, "errors": []}
        if dry_run or not changes:
            return result
        for gender in GENDERS:
            self.users.set_gender_many([item["id"] for item in changes if item["gender"] == gender], gender)
        self.log("account.genders_imported", "accounts",
                 f"Set the gender of {plural(len(changes), 'student')} from a class list.", ("user", None, ""))
        self.commit()
        return {**result, "updated": True}

    @staticmethod
    def clean_gender_row(record):
        """(name as written, "male" or "female") from one class list row. The name is one "Last, First M." text,
        or put together from Last name / First name / Middle initial columns."""
        name = clean_name(record.get("name"))
        if not name and (record.get("last_name") or record.get("first_name")):
            name = display_name(clean_name(record.get("last_name")), clean_name(record.get("first_name")),
                                clean_middle_initial(record.get("middle_initial")))
        if not name:
            raise ValidationError("The name is missing.")
        return name, gender_from_text(record.get("gender"))

    @staticmethod
    def match_last_first(name, by_last_first):
        """The students with this last + first name, for a list written without (or with another) middle initial.
        [] when the name can't be split into Last, First."""
        try:
            last, first, _ = split_full_name(name)
        except ValidationError:
            return []
        return by_last_first.get(name_key(f"{last} {first}"), [])

    def free_username(self, first_name, last_name, used):
        """A username made from the name that nobody has: jdelacruz, jdelacruz2, jdelacruz3..."""
        name = display_name(last_name, first_name)
        base = suggest_username(first_name, last_name) or "student"
        candidates = ([base] if len(base) >= 3 else []) + [f"{base[:27]}{n}" for n in range(2, 10000)]
        for candidate in candidates:
            if candidate not in used and not self.users.username_taken(candidate):
                return candidate
        raise ValidationError(f"Could not make a username for {name}. Type one in the file.")

