"""Check by question: one question of an assignment for the whole class, with the same answers grouped."""

from myguro.domain.grading import clean_feedback, close_to_key, teacher_points
from myguro.domain.text import normalize, plural
from myguro.errors import NotFoundError, ValidationError
from myguro.services.presenters import class_title
from myguro.services.results import ResultsService

# Multiple choice, true or false and matching have one right answer each, so they never need a look
CHECKABLE_TYPES = ("short_answer", "identification", "fill_blank")
MAX_CHANGES = 1000  # answers saved in one request (a whole class is far fewer)


def needs_look(question, row):
    """True when the teacher should look at this answer: a short answer not scored yet, or a typed answer
    (identification, fill in the blank) that did not get full points."""
    if question["type"] == "short_answer":
        return row["points"] is None and row["answer"] is not None
    return row["answer"] is not None and (row["points"] or 0) < question["points"]


def is_close(question, answer):
    """A typed answer close to the key (see close_to_key); for fill in the blank, any blank that is wrong but
    close."""
    if question["type"] == "identification":
        return close_to_key(answer, question["answer"])
    return any(close_to_key(given, accepted) for given, accepted in zip(answer, question["answer"]))


def group_key(answer):
    """Answers written the same way, ignoring capitals and spaces, are one group: "thales " and "Thales"."""
    if isinstance(answer, list):
        return tuple(normalize(item) for item in answer)
    return normalize(answer)


class CheckByQuestionService(ResultsService):
    """A teacher checks one question for every student at once. Scores are saved only when the teacher presses
    Save; the one-student checking page is unchanged."""

    def numbered_questions(self, activity_id):
        """[(number, question, section title)] of the questions that can need a look, numbered like the sheet."""
        found = []
        number = 0
        for section in self.activities.sections(activity_id):
            for question in section["questions"]:
                number += 1
                if question["type"] in CHECKABLE_TYPES:
                    found.append((number, question, section["title"]))
        return found

    def require_question(self, activity_id, question_id):
        """(number, question) of a checkable question of this sheet, or NotFoundError."""
        for number, question, _ in self.numbered_questions(activity_id):
            if question["id"] == question_id:
                return number, question
        raise NotFoundError("Question not found.")

    def counted_rows(self, assignment, question_id=None):
        """The answers that count, of the students who have this assignment and are not excluded, each with the
        student's name."""
        excluded = set(self.assignments.excluded_ids(assignment["id"]))
        names = {student["id"]: student["name"] for student in self.assignments.students(assignment)
                 if student["id"] not in excluded}
        return [{**row, "name": names[row["student_id"]]}
                for row in self.submissions.counted_answers(assignment["id"], question_id)
                if row["student_id"] in names]

    def questions(self, assignment_id):
        """The questions of the assignment that can need a look, each with how many answers to look at."""
        assignment = self.require(assignment_id)
        rows = self.counted_rows(assignment)
        result = []
        for number, question, section_title in self.numbered_questions(assignment["activity_id"]):
            result.append({
                "id": question["id"], "number": number, "type": question["type"], "prompt": question["prompt"],
                "points": question["points"], "section": section_title,
                "to_look_at": sum(row["question_id"] == question["id"] and needs_look(question, row) for row in rows),
            })
        return {
            "assignment": {"id": assignment_id, "title": assignment["title"],
                           "class_name": class_title(assignment["class_name"], assignment["class_subject"])},
            "questions": result,
        }

    def answers(self, assignment_id, question_id):
        """One question's answers. A short answer: a row per student (the ones not scored yet first). A typed answer:
        the ones without full points, grouped by the same answer, the ones close to the key first."""
        assignment = self.require(assignment_id)
        number, question = self.require_question(assignment["activity_id"], question_id)
        rows = sorted(self.counted_rows(assignment, question_id), key=lambda row: row["name"].casefold())
        data = {"question": {"id": question["id"], "number": number, "type": question["type"],
                             "prompt": question["prompt"], "points": question["points"], "answer": question["answer"]}}
        if question["type"] == "short_answer":
            data["rows"] = sorted(
                ({"submission_id": row["submission_id"], "name": row["name"], "answer": row["answer"],
                  "points": row["points"], "feedback": row["feedback"]}
                 for row in rows if row["answer"] is not None),
                key=lambda row: row["points"] is not None)  # stable: names stay A to Z inside each part
            return data
        groups = {}
        for row in rows:
            if not needs_look(question, row):
                continue
            group = groups.setdefault(group_key(row["answer"]), {
                "answer": row["answer"], "close": is_close(question, row["answer"]), "students": []})
            group["students"].append({"submission_id": row["submission_id"], "name": row["name"],
                                      "points": row["points"]})
        for group in groups.values():
            points = {student["points"] for student in group["students"]}
            group["points"] = points.pop() if len(points) == 1 else None  # None: the students got different points
        data["groups"] = sorted(groups.values(), key=lambda group: (not group["close"], -len(group["students"])))
        return data

    def save(self, assignment_id, question_id, changes):
        """Save the points (and remarks) of one question for many students at once: changes is
        [{submission_id, points, feedback (optional)}]. All are saved or none. One log entry."""
        assignment = self.require_open(assignment_id)
        number, question = self.require_question(assignment["activity_id"], question_id)
        if not isinstance(changes, list) or not changes:
            raise ValidationError("Nothing to save.")
        if len(changes) > MAX_CHANGES:
            raise ValidationError("Too many answers at once.")
        counted = {row["submission_id"]: row for row in self.counted_rows(assignment, question_id)}
        saved = 0
        for change in changes:
            if not isinstance(change, dict):
                raise ValidationError("Points are not valid.")
            row = counted.get(change.get("submission_id"))
            if row is None:
                # A student tried again or was excluded after the page was loaded
                raise ValidationError("Some answers changed since the page was loaded. Reload the page.")
            points = teacher_points(question, change.get("points"))
            feedback = clean_feedback(change["feedback"]) if "feedback" in change else row["feedback"]
            if points == row["points"] and feedback == row["feedback"]:
                continue
            self.submissions.set_teacher_points(row["submission_id"], question["id"],
                                                None if points is None else int(points == question["points"]), points)
            self.submissions.set_feedback(row["submission_id"], question["id"], feedback)
            saved += 1
        if saved:
            self.log("checking.by_question", "checking",
                     f"Checked question {number} for {plural(saved, 'student')}.",
                     ("assignment", assignment_id, f"{assignment['title']} - "
                                                   f"{class_title(assignment['class_name'], assignment['class_subject'])}"))
        self.commit()
        return {"saved": saved}
