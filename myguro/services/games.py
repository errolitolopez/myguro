"""Game mode: a student plays an activity one question at a time against the clock, for game points and a
leaderboard. The answers go into the attempt like any sheet's, so results, the gradebook and exports are unchanged;
only the game points (speed and streaks) are extra, in game_answers."""

import time

from myguro.domain import game as rules
from myguro.domain import shuffle
from myguro.domain.grading import check_answer, clean_student_answer, question_for_student
from myguro.domain.work import can_try_again
from myguro.errors import NotFoundError, ValidationError
from myguro.repositories import GameRepository
from myguro.services.base import Service
from myguro.services.presenters import class_title
from myguro.services.student_work import StudentWorkService


def now():
    """Unix seconds. A function of its own so the tests can move the clock."""
    return time.time()


class GameService(Service):
    """Playing a game (students) and its leaderboard (the teacher, and the top places for students)."""

    def __init__(self, db, user=None):
        super().__init__(db, user)
        self.games = GameRepository(db)
        self.work = StudentWorkService(db, user)

    # --- Student ----------------------------------------------------------------------------

    def require_game(self, assignment_id):
        """The assignment, if this student was given it and it is a game; else NotFoundError."""
        assignment = self.work.require(assignment_id)
        if not assignment["game_seconds"]:
            raise NotFoundError("Activity not found.")
        return assignment

    def require_playable(self, assignment_id):
        """Like require_game(), but only while it is open in the current school year."""
        self.require_game(assignment_id)
        return self.work.require_answerable(assignment_id)

    def exists(self, assignment_id):
        assignment = self.assignments.get_for_student(assignment_id, self.user["id"])
        return assignment is not None and bool(assignment["game_seconds"])

    def order(self, assignment, attempt):
        """(questions, seed): every question of the sheet in this student's own order for this attempt (all parts
        together; a new attempt gets a new order). A game never has short answers: they are left out to be safe."""
        questions = [question for question in self.activities.questions(assignment["activity_id"])
                     if question["type"] != "short_answer"]
        seed = shuffle.seed_for(self.user["id"], assignment["id"], attempt)
        return [questions[place] for place in shuffle.permutation(len(questions), seed, "game")], seed

    @staticmethod
    def choice_order(question, seed):
        """The shown order of a multiple choice question's choices (None for other types): a game always shuffles."""
        if question["type"] != "multiple_choice":
            return None
        return shuffle.choice_order(len(question["choices"]), seed, question["id"])

    def question_json(self, question, seed, number, time_left):
        """The question on the student's screen: no answer key, choices in their shuffled order."""
        result = question_for_student(question)
        order = self.choice_order(question, seed)
        if order:
            result["choices"] = [question["choices"][place] for place in order]
        return {**result, "number": number, "time_left": round(time_left, 1)}

    def right_answer(self, question, seed):
        """The answer key as the student's screen shows it, to show after they answer: a choice's place, true /
        false, the first accepted text, the first accepted text per blank, or the choice for each matching item."""
        answer, kind = question["answer"], question["type"]
        if kind == "multiple_choice":
            return shuffle.to_shown(self.choice_order(question, seed), answer)
        if kind == "identification":
            return answer[0]
        if kind == "fill_blank":
            return [accepted[0] for accepted in answer]
        if kind == "matching":
            return [match["match"] for match in answer]
        return answer

    @staticmethod
    def last_answered(rows):
        """The row of the question answered last, or None."""
        answered = [row for row in rows.values() if row["answered_at"] is not None]
        return max(answered, key=lambda row: row["answered_at"]) if answered else None

    def state(self, assignment_id, result=None):
        """Everything the game page shows: the score so far, the question on the screen (if any), and when it is
        finished the leaderboard. result = what the student just answered (see answer())."""
        assignment = self.require_game(assignment_id)
        submission = self.submissions.latest(assignment_id, self.user["id"])
        attempt = submission["attempt"] if submission else 1
        questions, seed = self.order(assignment, attempt)
        rows = self.games.rows(submission["id"]) if submission else {}
        answered = [row for row in rows.values() if row["answered_at"] is not None]
        finished = bool(submission and submission["submitted_at"])
        question = None
        if submission and not finished:
            for number, item in enumerate(questions, start=1):
                row = rows.get(item["id"])
                if row and row["answered_at"] is None:
                    # On the screen: the time left is worked out here, so a reload never gives more time.
                    time_left = max(0, assignment["game_seconds"] - (now() - row["shown_at"]))
                    question = self.question_json(item, seed, number, time_left)
                    break
        last = self.last_answered(rows)
        is_open = assignment["status"] == "open"
        return {
            "id": assignment_id,
            "title": assignment["title"],
            "subject": assignment["subject"],
            "class_name": class_title(assignment["class_name"], assignment["class_subject"]),
            "teacher": assignment["teacher"],
            "seconds": assignment["game_seconds"],
            "total": len(questions),
            "answered": len(answered),
            "right": sum(row["correct"] for row in answered),
            "points": sum(row["points"] for row in answered),
            "streak": last["streak"] if last else 0,
            "question": question,
            "started": submission is not None,
            "finished": finished,
            "paper": bool(submission and submission["paper"]),
            "late": bool(finished and submission["late"]),
            "attempt": attempt,
            "max_attempts": assignment["max_attempts"],
            "closed": assignment["status"] == "closed",
            "can_retry": bool(finished and is_open and can_try_again(submission, assignment["max_attempts"])),
            "result": result,
            "leaderboard": self.student_board(assignment) if finished else None,
        }

    def next(self, assignment_id):
        """Put the next question on the student's screen and start its timer. The question already on the screen
        stays (a reload or a double tap does not skip it). Starts the attempt the first time."""
        assignment = self.require_playable(assignment_id)
        submission = self.work.current_attempt(assignment_id)  # refuses once this attempt was submitted
        questions, _ = self.order(assignment, submission["attempt"])
        rows = self.games.rows(submission["id"])
        if not any(row["answered_at"] is None for row in rows.values()):
            waiting = [question for question in questions if question["id"] not in rows]
            if waiting:
                self.games.show(submission["id"], waiting[0]["id"], now())
            else:  # nothing to play (a sheet without questions): it is simply handed in
                self.work.hand_in(assignment, submission, self.activities.questions(assignment["activity_id"]))
        self.commit()
        return self.state(assignment_id)

    def answer(self, assignment_id, posted):
        """Check the answer to the question on the screen ({question_id, answer}; answer null = time ran out) and
        give its game points. After the time (and GRACE_SECONDS) the answer counts as not answered. The last
        question hands the attempt in, like Submit."""
        assignment = self.require_playable(assignment_id)
        submission = self.work.current_attempt(assignment_id)
        questions, seed = self.order(assignment, submission["attempt"])
        rows = self.games.rows(submission["id"])
        question = next((item for item in questions if item["id"] == posted.get("question_id")), None)
        row = rows.get(question["id"]) if question else None
        if row is None or row["answered_at"] is not None:
            raise ValidationError("This question is no longer on your screen.")

        answered_at = now()
        limit = assignment["game_seconds"]
        in_time = rules.in_time(row["shown_at"], answered_at, limit)
        value = posted.get("answer")
        if not in_time:
            value = None
        else:
            order = self.choice_order(question, seed)
            if order:  # the student tapped a place on their screen; it is saved as the teacher's choice
                value = shuffle.to_stored(order, value)
            value = clean_student_answer(question, value)
        self.submissions.save_answer(submission["id"], question["id"], value)
        self.submissions.touch(submission["id"])

        _, earned = check_answer(question, value)
        fully_right = earned == question["points"]
        last = self.last_answered(rows)
        streak = rules.next_streak(last["streak"] if last else 0, fully_right)
        points = rules.game_points(earned, question["points"], rules.seconds_used(row["shown_at"], answered_at, limit),
                                   limit, streak)
        self.games.answer(submission["id"], question["id"], answered_at, fully_right, points, streak)

        if len([item for item in rows.values() if item["answered_at"] is not None]) + 1 >= len(questions):
            self.work.hand_in(assignment, submission, self.activities.questions(assignment["activity_id"]))
        self.commit()
        return self.state(assignment_id, {
            "question_id": question["id"],
            "right": fully_right,
            "earned": earned,
            "possible": question["points"],
            "points": points,
            "streak": streak,
            "in_time": in_time,
            "right_answer": self.right_answer(question, seed),
        })

    def student_board(self, assignment):
        """What students see after they finish: the top places (short names) and their own place. Only students
        who started are ranked, so nobody reads "you are 3rd" because others have not played yet."""
        rows = [row for row in self.board_rows(assignment) if row["status"] != "not_started"]
        ranked = rules.ranked(rows)
        mine = next((row for row in ranked if row["student_id"] == self.user["id"]), None)
        return {
            "top": [{"rank": row["rank"], "name": row["short_name"], "points": row["points"],
                     "me": row["student_id"] == self.user["id"]} for row in ranked[:rules.TOP_FOR_STUDENTS]],
            "rank": mine["rank"] if mine else None,
            "players": len(ranked),
        }

    # --- Teacher ----------------------------------------------------------------------------

    def board_rows(self, assignment):
        """Every student of the assignment (not the excluded ones) with their latest attempt's game points."""
        excluded = set(self.assignments.excluded_ids(assignment["id"]))
        totals = {row["student_id"]: row for row in self.games.totals(assignment["id"])}
        rows = []
        for student in self.assignments.students(assignment):
            if student["id"] in excluded:
                continue
            total = totals.get(student["id"])
            rows.append({
                "student_id": student["id"],
                "name": student["name"],
                "short_name": rules.short_name(student["first_name"], student["last_name"], student["name"]),
                "points": total["points"] if total else 0,
                "right": total["right"] if total else 0,
                "answered": total["answered"] if total else 0,
                "status": "not_started" if total is None else "finished" if total["submitted_at"] else "playing",
            })
        return rows

    def teacher_game_exists(self, assignment_id):
        assignment = self.assignments.get_for_teacher(assignment_id, self.user["id"])
        return assignment is not None and bool(assignment["game_seconds"])

    def leaderboard(self, assignment_id):
        """The teacher's leaderboard of a game they gave: every student ranked by game points."""
        assignment = self.assignments.get_for_teacher(assignment_id, self.user["id"])
        if assignment is None or not assignment["game_seconds"]:
            raise NotFoundError("Not found.")
        rows = rules.ranked(self.board_rows(assignment))
        questions = [question for question in self.activities.questions(assignment["activity_id"])
                     if question["type"] != "short_answer"]
        return {
            "assignment": {
                "id": assignment_id,
                "title": assignment["title"],
                "class_name": class_title(assignment["class_name"], assignment["class_subject"]),
                "seconds": assignment["game_seconds"],
                "status": assignment["status"],
                "total": len(questions),
            },
            "students": [{key: row[key] for key in ("student_id", "name", "points", "right", "answered", "status",
                                                    "rank")} for row in rows],
            "summary": {status: sum(row["status"] == status for row in rows)
                        for status in ("finished", "playing", "not_started")},
        }
