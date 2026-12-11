from myguro.config import school_today
from myguro.domain import shuffle
from myguro.domain.grading import clean_student_answer, question_for_student
from myguro.domain.record import build_record
from myguro.domain.terms import in_term
from myguro.domain.work import can_try_again, is_late
from myguro.errors import NotFoundError, ValidationError
from myguro.services.attempts import grade_attempt
from myguro.services.base import Service
from myguro.services.presenters import class_title
from myguro.services.settings import SettingsService
from myguro.services.terms import TermService


class StudentWorkService(Service):
    """A student answering what was given to them: saved as they go, submitted, tried again."""

    def require(self, assignment_id):
        """The assignment, if this student was given it; else NotFoundError."""
        assignment = self.assignments.get_for_student(assignment_id, self.user["id"])
        if assignment is None:
            raise NotFoundError("Activity not found.")
        return assignment

    def require_open(self, assignment_id):
        """Like require(), but only while its school year is the current one (past years are read-only)."""
        assignment = self.require(assignment_id)
        self.require_open_year(assignment["school_year_id"])
        return assignment

    def require_answerable(self, assignment_id):
        """Like require_open(), but only while the teacher has it open: a closed activity can be read, not answered."""
        assignment = self.require_open(assignment_id)
        if assignment["status"] != "open":
            raise ValidationError("This activity is closed. You can read it, but you can't change your answers.")
        return assignment

    def require_sheet(self, assignment_id):
        """Like require_answerable(), for answering on the sheet: a game is answered only on its game page, where
        the server keeps the timer (services/games.py)."""
        assignment = self.require_answerable(assignment_id)
        if assignment["game_seconds"]:
            raise ValidationError("This activity is a game. Play it from My activities.")
        return assignment

    def exists(self, assignment_id):
        return self.assignments.get_for_student(assignment_id, self.user["id"]) is not None

    def is_game_to_play(self, assignment_id):
        """True for an open game this student has not finished: it opens on its game page, not on the sheet."""
        assignment = self.assignments.get_for_student(assignment_id, self.user["id"])
        if assignment is None or not assignment["game_seconds"] or assignment["status"] != "open":
            return False
        submission = self.submissions.latest(assignment_id, self.user["id"])
        return not (submission and submission["submitted_at"])

    def list(self):
        """Everything given to the student, with how far they are: for My activities."""
        today = school_today().isoformat()
        result = []
        for row in self.assignments.list_for_student(self.user["id"], self.year_id()):
            if row["submitted_at"]:
                status = "submitted"
            elif row["submission_id"]:
                status = "in_progress"
            else:
                status = "not_started"
            result.append({
                "id": row["id"],
                "title": row["title"],
                "subject": row["subject"],
                "class_name": class_title(row["class_name"], row["class_subject"]),
                "teacher": row["teacher"],
                "teacher_id": row["teacher_id"],
                "due_date": row["due_date"],
                "term_id": row["term_id"],  # the term it counts in (None = no term), for the term filter
                # Overdue only when nothing was ever submitted
                "overdue": bool(row["due_date"] and row["last_id"] is None and today > row["due_date"]),
                "status": status,
                # How far the attempt being answered is: "3 of 10 answered" (a saved answer is one row)
                "questions": row["question_count"],
                "answered": row["answered_count"] if row["submission_id"] and not row["submitted_at"] else 0,
                "attempt": row["attempt"] or 0,
                "max_attempts": row["max_attempts"],
                "game_seconds": row["game_seconds"],  # a game (opened on its game page), else None
                "closed": row["assignment_status"] == "closed",
                # Re-opened after a close: whatever is submitted now is marked late.
                "reopened": row["assignment_status"] == "open" and bool(row["reopened_at"]),
                "can_retry": status == "submitted" and row["assignment_status"] == "open"
                and can_try_again(row, row["max_attempts"]),
                "late": bool(row["last_late"]),
                "paper": bool(row["last_paper"]),
                # Submitted at least once (stays true while trying again)
                "done": row["last_id"] is not None,
                # When the attempt that counts was submitted (UTC), for the dashboard's latest score
                "submitted_at": row["last_submitted_at"],
                "scores_released": bool(row["scores_released"]),
                # The score that counts: the latest submitted attempt. Hidden until the teacher
                # releases the scores.
                "score": self.score(row["last_id"], row["activity_id"])["total"]
                if row["last_id"] and row["scores_released"] else None,
            })
        return result

    def record(self, term="all"):
        """The student's own record: scores by teacher and subject, with averages, for the school year
        being looked at. Only released scores are in it (list() leaves the others out). term: "all" (the whole
        year), "none" or a term id of that year: only the activities given in that term, and their averages."""
        term_filter, term_info = TermService(self.db, self.user).filter_for(term, self.year_id())
        return {**build_record([item for item in self.list() if in_term(item["term_id"], term_filter)]),
                "term": term_info}

    def shuffling(self, assignment, attempt):
        """(seed, shuffle questions, shuffle choices) for this student's attempt: the choices of the teacher who
        wrote the sheet (a beta each teacher turns on). The seed makes the order the same on every visit."""
        chosen = SettingsService(self.db, self.user).teacher_settings(assignment["teacher_id"])
        return (shuffle.seed_for(self.user["id"], assignment["id"], attempt),
                chosen["shuffle_questions"], chosen["shuffle_choices"])

    def choice_orders(self, assignment, attempt, questions):
        """{question id: order} for the multiple choice questions whose choices are shuffled for this student
        (empty when the teacher has it off). Answers are always stored by the teacher's own order, so
        grading and the teacher's views never change; only what the student sees is shuffled."""
        seed, _, choices_on = self.shuffling(assignment, attempt)
        if not choices_on:
            return {}
        return {question["id"]: shuffle.choice_order(len(question["choices"]), seed, question["id"])
                for question in questions if question["type"] == "multiple_choice"}

    def detail(self, assignment_id):
        """The sheet to answer (no answer keys), the saved answers, and the score that counts."""
        assignment = self.require(assignment_id)
        submission = self.submissions.latest(assignment_id, self.user["id"])
        last_submitted = self.submissions.latest(assignment_id, self.user["id"], submitted_only=True)
        sections = self.activities.sections(assignment["activity_id"])
        attempt = submission["attempt"] if submission else 1
        seed, questions_on, _ = self.shuffling(assignment, attempt)
        orders = self.choice_orders(assignment, attempt,
                                    [question for section in sections for question in section["questions"]])
        for section in sections:
            section["questions"] = [question_for_student(question) for question in section["questions"]]
            for question in section["questions"]:
                if question["id"] in orders:
                    question["choices"] = [question["choices"][place] for place in orders[question["id"]]]
            if questions_on and section["kind"] == "activity":
                section["questions"] = shuffle.shuffled_questions(section["questions"], seed, section["id"])
        # The parts marked as done in the attempt being answered (only parts still on the sheet).
        part_ids = [section["id"] for section in sections if section["kind"] == "activity"]
        done = self.submissions.done_sections(submission["id"]) \
            if submission and not submission["submitted_at"] else set()
        feedback = self.submissions.feedback(last_submitted["id"]) \
            if last_submitted and assignment["scores_released"] and submission["submitted_at"] else {}
        return {
            "id": assignment_id,
            "title": assignment["title"],
            "subject": assignment["subject"],
            "class_name": class_title(assignment["class_name"], assignment["class_subject"]),
            "teacher": assignment["teacher"],
            "due_date": assignment["due_date"],
            "sections": sections,
            # A submitted attempt shows the blank sheet until the teacher releases the scores, so
            # answers can't be passed around; after that the student sees their own answers.
            "answers": {} if submission and submission["submitted_at"] and not assignment["scores_released"]
            else {question_id: shuffle.to_shown(orders[question_id], answer) if question_id in orders else answer
                  for question_id, answer in self.submissions.answers(submission["id"] if submission else None).items()},
            "submitted_at": submission["submitted_at"] if submission else None,
            # The answer page shows one part at a time; these parts are done and can only be read.
            "done_sections": [section_id for section_id in part_ids if section_id in done],
            "attempt": submission["attempt"] if submission else 1,
            "max_attempts": assignment["max_attempts"],
            "game_seconds": assignment["game_seconds"],  # a game: answered on its game page, not here
            # A closed activity is final: it can be read again, not answered or tried again.
            "closed": assignment["status"] == "closed",
            # Re-opened after a close: whatever is submitted now is marked late.
            "reopened": assignment["status"] == "open" and bool(assignment["reopened_at"]),
            "can_retry": bool(submission and submission["submitted_at"] and assignment["status"] == "open"
                              and can_try_again(submission, assignment["max_attempts"])),
            # The latest submitted attempt counts. While working on a new attempt, this is the
            # earlier one's score (submitting again replaces it).
            # Hidden until the teacher releases the scores.
            "scores_released": bool(assignment["scores_released"]),
            "score": self.score(last_submitted["id"], assignment["activity_id"])
            if last_submitted and assignment["scores_released"] else None,
            # The teacher's remarks, only on the submitted sheet and once the scores are released.
            "feedback": feedback,
            "late": bool(last_submitted and last_submitted["late"]),
            "paper": bool(last_submitted and last_submitted["paper"]),
            "note": last_submitted["note"] if last_submitted and assignment["scores_released"] else "",
        }

    def current_attempt(self, assignment_id):
        """The attempt being answered, made (as attempt 1) the first time they save."""
        submission = self.submissions.latest(assignment_id, self.user["id"])
        if submission and submission["submitted_at"]:
            raise ValidationError("You already submitted this activity.")
        if submission is None:
            self.submissions.create_attempt(assignment_id, self.user["id"], 1)
            submission = self.submissions.latest(assignment_id, self.user["id"])
        return submission

    def attempt_sheet(self, assignment, submission):
        """(sections, questions, locked question ids, done part ids) of the attempt being answered. A question is
        locked when its part was marked as done: its saved answer stays as it is."""
        sections = self.activities.sections(assignment["activity_id"])
        done = self.submissions.done_sections(submission["id"])
        locked = {question["id"] for section in sections if section["id"] in done for question in section["questions"]}
        return sections, [question for section in sections for question in section["questions"]], locked, done

    def save_answers(self, submission, questions, posted, orders=None, locked=()):
        """Save the posted {question id: answer} (only questions of this sheet). orders = the shuffled choice
        orders of this student (see choice_orders): a posted choice is the place on their screen, and is saved as
        the place in the teacher's list. Answers to locked questions (a part marked as done) are left out."""
        if not isinstance(posted, dict):
            raise ValidationError("Answers are not valid.")
        orders = orders or {}
        posted = {key: shuffle.to_stored(orders[int(key)], value) if str(key).isdigit() and int(key) in orders else value
                  for key, value in posted.items()}
        by_id = {str(question["id"]): question for question in questions}
        for key, value in posted.items():
            question = by_id.get(str(key))
            if question is None or question["id"] in locked:
                continue  # a question removed by the teacher while the student worked, or in a part already done
            self.submissions.save_answer(submission["id"], question["id"], clean_student_answer(question, value))
        self.submissions.touch(submission["id"])

    def save(self, assignment_id, posted):
        """Save answers while working (called automatically as the student types)."""
        assignment = self.require_sheet(assignment_id)
        submission = self.current_attempt(assignment_id)
        _, questions, locked, _ = self.attempt_sheet(assignment, submission)
        self.save_answers(submission, questions, posted, self.choice_orders(assignment, submission["attempt"], questions),
                          locked)
        self.commit()

    def mark_part_done(self, assignment_id, section_id, posted):
        """Save the last answers of a part (an activity section), then mark it as done: the answer page moves on to
        the next part, and this one can be read again but not changed until the next try. Not logged, like saving."""
        assignment = self.require_sheet(assignment_id)
        submission = self.current_attempt(assignment_id)
        sections, questions, locked, done = self.attempt_sheet(assignment, submission)
        part_ids = [section["id"] for section in sections if section["kind"] == "activity"]
        if section_id not in part_ids:
            raise NotFoundError("Part not found.")
        if section_id not in done:
            self.save_answers(submission, questions, posted,
                              self.choice_orders(assignment, submission["attempt"], questions), locked)
            self.submissions.set_done_sections(submission["id"], [part for part in part_ids
                                                                   if part in done or part == section_id])
            self.commit()
        return self.detail(assignment_id)

    def submit(self, assignment_id, posted):
        """Save the last answers, check them, and submit. Late when after the due date, or after the teacher
        re-opened the activity."""
        assignment = self.require_sheet(assignment_id)
        submission = self.current_attempt(assignment_id)
        _, questions, locked, _ = self.attempt_sheet(assignment, submission)
        self.save_answers(submission, questions, posted, self.choice_orders(assignment, submission["attempt"], questions),
                          locked)
        self.hand_in(assignment, submission, questions)
        self.commit()
        return self.detail(assignment_id)

    def hand_in(self, assignment, submission, questions):
        """Check the attempt's saved answers and mark it submitted (late after the due date or a re-open), with its
        log entry. Does not commit. Also the end of a game (services/games.py)."""
        grade_attempt(self, assignment["id"], submission, questions, self.user["id"])
        self.submissions.mark_submitted(submission["id"], is_late(assignment["due_date"], school_today(),
                                                                  reopened=bool(assignment["reopened_at"])))
        self.log("student.submitted", "students", f"Submitted {assignment['title']} ({assignment['class_name']}), "
                 f"attempt {submission['attempt']}.", ("assignment", assignment["id"], assignment["title"]))

    def retry(self, assignment_id):
        """Start the next attempt, if the activity allows more. It starts with the answers of the
        last attempt so the student only changes what they want (a game starts empty: it is played again)."""
        assignment = self.require_answerable(assignment_id)
        submission = self.submissions.latest(assignment_id, self.user["id"])
        if submission is None or not submission["submitted_at"]:
            raise ValidationError("Submit this activity first.")
        if submission["paper"]:
            raise ValidationError("Your teacher already scored this from your paper.")
        if not can_try_again(submission, assignment["max_attempts"]):
            raise ValidationError("You have used all your tries for this activity.")
        new_id = self.submissions.create_attempt(assignment_id, self.user["id"], submission["attempt"] + 1)
        if not assignment["game_seconds"]:
            self.submissions.copy_answers(submission["id"], new_id)
        self.log("student.retry", "students", f"Started another try of {assignment['title']} "
                 f"({assignment['class_name']}).", ("assignment", assignment_id, assignment["title"]))
        self.commit()
        return self.detail(assignment_id)
