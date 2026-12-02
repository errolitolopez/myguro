from myguro.domain.accounts import display_name
from myguro.repositories.base import Repository

# The status filter on the students page, as the badge in each row shows it
STATUS_WHERE = {
    "active": "active = 1 AND must_change_password = 0",
    "pending": "active = 1 AND must_change_password = 1",  # not logged in yet
    "deactivated": "active = 0",
}

# The recovery code filter: a code only counts while it has uses left (as the badge shows it)
RECOVERY_WHERE = {
    "yes": "id IN (SELECT user_id FROM recovery_codes WHERE uses_left > 0)",
    "no": "id NOT IN (SELECT user_id FROM recovery_codes WHERE uses_left > 0)",
}

# The gender filter: "none" finds the accounts made before gender was asked for
GENDER_WHERE = {
    "male": "gender = 'male'",
    "female": "gender = 'female'",
    "none": "gender = ''",
}


class UserRepository(Repository):
    def get(self, user_id):
        return self.one("SELECT * FROM users WHERE id = ?", (user_id,))

    def get_active(self, user_id):
        return self.one("SELECT * FROM users WHERE id = ? AND active = 1", (user_id,))

    def by_username(self, username):
        return self.one("SELECT * FROM users WHERE username = ?", (username,))

    def username_taken(self, username):
        return self.by_username(username) is not None

    def student_grades(self):
        """The grades at least one student has."""
        return {row["grade"] for row in self.all("SELECT DISTINCT grade FROM users WHERE role = 'student'")}

    def get_account(self, user_id):
        """A teacher, student or supervisor account (never the admin)."""
        return self.one("SELECT * FROM users WHERE id = ? AND role IN ('teacher', 'student', 'supervisor')",
                        (user_id,))

    def get_student(self, student_id, active_only=False):
        return self.one("SELECT * FROM users WHERE id = ? AND role = 'student'"
                        + (" AND active = 1" if active_only else ""), (student_id,))

    # The sort choices; the SQL is picked from here, never built from the request.
    # A login not recorded yet (NULL) always goes last.
    SORT_ORDER = {
        "name": "active DESC, name COLLATE NOCASE, id",
        "name_desc": "name COLLATE NOCASE DESC, id DESC",
        "login_new": "last_login_at IS NULL, last_login_at DESC, name COLLATE NOCASE, id",
        "login_old": "last_login_at IS NULL, last_login_at ASC, name COLLATE NOCASE, id",
    }

    @staticmethod
    def _matching(role, pattern, grade, section_pattern=None, status=None, recovery=None, gender=None):
        """WHERE for accounts of this role whose name, username or section matches the LIKE
        pattern; grade filters exactly ("" = no grade, None = any). Advanced filters: the
        section contains section_pattern, status is one of STATUS_WHERE (active, pending = not logged in yet, deactivated), recovery is
        yes / no (has a recovery code with uses left), and gender is one of GENDER_WHERE (none = not set)."""
        where = ("role = ? AND (name LIKE ? ESCAPE '\\' OR username LIKE ? ESCAPE '\\' "
                 "OR section LIKE ? ESCAPE '\\')")
        params = [role, pattern, pattern, pattern]
        if grade is not None:
            where += " AND grade = ?"
            params.append(grade)
        if section_pattern is not None:
            where += " AND section LIKE ? ESCAPE '\\'"
            params.append(section_pattern)
        if status in STATUS_WHERE:
            where += f" AND {STATUS_WHERE[status]}"
        if recovery in RECOVERY_WHERE:
            where += f" AND {RECOVERY_WHERE[recovery]}"
        if gender in GENDER_WHERE:
            where += f" AND {GENDER_WHERE[gender]}"
        return where, params

    def count_matching(self, role, pattern, grade=None, section_pattern=None, status=None, recovery=None,
                       gender=None):
        where, params = self._matching(role, pattern, grade, section_pattern, status, recovery, gender)
        return self.value(f"SELECT COUNT(*) FROM users WHERE {where}", params)

    def search(self, role, pattern, grade=None, section_pattern=None, status=None, recovery=None, gender=None,
               limit=20, offset=0, sort="name"):
        """One page of the matching accounts. sort "name" (default): active ones first, then by name
        (Last, First = by last name); "name_desc": by name from Z to A; "login_new" / "login_old": by last login."""
        where, params = self._matching(role, pattern, grade, section_pattern, status, recovery, gender)
        return self.all(f"SELECT * FROM users WHERE {where} ORDER BY {self.SORT_ORDER[sort]} "
                        "LIMIT ? OFFSET ?", [*params, limit, offset])

    def matching_ids(self, role, pattern, grade=None, section_pattern=None, status=None, recovery=None,
                     gender=None):
        """Ids of every account matching a search (all pages)."""
        where, params = self._matching(role, pattern, grade, section_pattern, status, recovery, gender)
        return [row["id"] for row in self.all(f"SELECT id FROM users WHERE {where}", params)]

    def count_students(self, user_ids):
        """How many of these ids are students."""
        marks = ",".join("?" * len(user_ids))
        return self.value(f"SELECT COUNT(*) FROM users WHERE role = 'student' AND id IN ({marks})", list(user_ids))

    def set_grade_many(self, user_ids, grade):
        self.db.executemany("UPDATE users SET grade = ? WHERE id = ?", [(grade, user_id) for user_id in user_ids])

    def set_section_many(self, user_ids, section):
        self.db.executemany("UPDATE users SET section = ? WHERE id = ?", [(section, user_id) for user_id in user_ids])

    def set_gender_many(self, user_ids, gender):
        self.db.executemany("UPDATE users SET gender = ? WHERE id = ?", [(gender, user_id) for user_id in user_ids])

    def count_without_gender(self):
        """{role: how many accounts have no gender yet} for teachers, students and supervisors (only roles
        that have some). The admin account is left out: it is made by the app and has none."""
        return {row["role"]: row["count"] for row in self.all(
            "SELECT role, COUNT(*) AS count FROM users WHERE gender = '' "
            "AND role IN ('teacher', 'student', 'supervisor') GROUP BY role")}

    def count_classes(self, user):
        """How many classes the teacher teaches or the student is in (a supervisor has none)."""
        if user["role"] == "supervisor":
            return 0
        if user["role"] == "teacher":
            return self.value("SELECT COUNT(*) FROM classes WHERE teacher_id = ?", (user["id"],))
        return self.value("SELECT COUNT(*) FROM class_students WHERE student_id = ?", (user["id"],))

    def active_teachers(self):
        """Every teacher account, by name (for the time records filter)."""
        return self.all("SELECT id, name FROM users WHERE role = 'teacher' ORDER BY name COLLATE NOCASE, id")

    def has_recovery_code(self, user_id):
        """Whether the person has a recovery code that still has uses left."""
        return bool(self.value("SELECT COUNT(*) FROM recovery_codes WHERE user_id = ? AND uses_left > 0",
                               (user_id,)))

    def create(self, names, username, password_hash, role, grade="", section="", must_change_password=True,
               active=True, gender=""):
        """names = (last name, first name, middle initial)."""
        return self.execute(
            "INSERT INTO users (name, last_name, first_name, middle_initial, username, password_hash, role, "
            "must_change_password, grade, section, gender, active, activated) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (display_name(*names), *names, username, password_hash, role, int(must_change_password), grade, section,
             gender, int(active), int(active)),
        ).lastrowid

    def set_names(self, user_id, names):
        """names = (last name, first name, middle initial); the shown name follows."""
        self.execute("UPDATE users SET name = ?, last_name = ?, first_name = ?, middle_initial = ? WHERE id = ?",
                     (display_name(*names), *names, user_id))

    def set_gender(self, user_id, gender):
        self.execute("UPDATE users SET gender = ? WHERE id = ?", (gender, user_id))

    def set_grade_section(self, user_id, grade, section):
        self.execute("UPDATE users SET grade = ?, section = ? WHERE id = ?", (grade, section, user_id))

    def set_last_login(self, user_id):
        """Remember now (UTC) as the person's last successful login."""
        self.execute("UPDATE users SET last_login_at = datetime('now') WHERE id = ?", (user_id,))

    def set_active(self, user_id, active):
        # Enabling once is forever: the account is no longer fresh.
        self.execute("UPDATE users SET active = ?, activated = MAX(activated, ?) WHERE id = ?",
                     (int(active), int(active), user_id))

    def inactive_ids(self, user_ids):
        """Of these ids, the accounts that are deactivated now."""
        marks = ",".join("?" * len(user_ids))
        return [row["id"] for row in self.all(
            f"SELECT id FROM users WHERE active = 0 AND id IN ({marks})", list(user_ids))]

    def activate_many(self, user_ids):
        self.db.executemany("UPDATE users SET active = 1, activated = 1 WHERE id = ?",
                            [(user_id,) for user_id in user_ids])

    def fresh_student_ids(self, user_ids):
        """Of these ids, the students who were never activated and have no submitted work."""
        marks = ",".join("?" * len(user_ids))
        return [row["id"] for row in self.all(
            f"SELECT id FROM users WHERE role = 'student' AND activated = 0 AND id IN ({marks}) "
            "AND id NOT IN (SELECT student_id FROM submissions)", list(user_ids))]

    def delete_students(self, user_ids):
        """Removes these students and their class, assignment and exclusion memberships."""
        rows = [(user_id,) for user_id in user_ids]
        self.db.executemany("DELETE FROM class_students WHERE student_id = ?", rows)
        self.db.executemany("DELETE FROM attendance WHERE student_id = ?", rows)
        self.db.executemany("DELETE FROM assignment_students WHERE student_id = ?", rows)
        self.db.executemany("DELETE FROM assignment_exclusions WHERE student_id = ?", rows)
        self.db.executemany("DELETE FROM users WHERE id = ? AND role = 'student'", rows)

    def set_password(self, user_id, password_hash, must_change_password):
        self.execute("UPDATE users SET password_hash = ?, must_change_password = ? WHERE id = ?",
                     (password_hash, int(must_change_password), user_id))

    def section_spelling(self, section, except_student_id=None):
        """How an existing section with this name is spelled ("Rizal" for "rizal"), or None."""
        row = self.one(
            "SELECT section FROM users WHERE role = 'student' AND section = ? COLLATE NOCASE "
            "AND id IS NOT ? LIMIT 1",
            (section, except_student_id),
        )
        return row["section"] if row else None

    def student_usernames_by_identity(self):
        """{(last name, first name, middle initial, grade, section) in lowercase: username} of every
        student, to spot a student who already exists."""
        return {
            tuple(row[key].casefold() for key in ("last_name", "first_name", "middle_initial", "grade", "section")):
                row["username"]
            for row in self.all("SELECT last_name, first_name, middle_initial, grade, section, username "
                                "FROM users WHERE role = 'student' ORDER BY id DESC")
        }

    def students_for_matching(self):
        """Every student with what a class list is matched on (name, last and first name) and what the preview
        shows."""
        return self.all("SELECT id, name, last_name, first_name, username, grade, section, gender FROM users "
                        "WHERE role = 'student' ORDER BY id")

    def count(self, role, active_only=False):
        return self.value("SELECT COUNT(*) FROM users WHERE role = ?" + (" AND active = 1" if active_only else ""),
                          (role,))
