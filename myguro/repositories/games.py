"""Game mode: when each question of an attempt was shown and answered, and the game points (game_answers)."""

from myguro.repositories.base import Repository


class GameRepository(Repository):
    def rows(self, submission_id):
        """{question id: row} of the questions shown in this attempt so far."""
        return {row["question_id"]: row for row in self.all(
            "SELECT * FROM game_answers WHERE submission_id = ?", (submission_id,))}

    def show(self, submission_id, question_id, at):
        """Note that a question is on the student's screen from `at` (Unix seconds): its timer starts."""
        self.execute("INSERT INTO game_answers (submission_id, question_id, shown_at) VALUES (?, ?, ?)",
                     (submission_id, question_id, at))

    def answer(self, submission_id, question_id, at, correct, points, streak):
        self.execute("UPDATE game_answers SET answered_at = ?, correct = ?, points = ?, streak = ? "
                     "WHERE submission_id = ? AND question_id = ?",
                     (at, int(correct), points, streak, submission_id, question_id))

    def totals(self, assignment_id):
        """Each student's latest attempt of the assignment with its game points, right answers and answered
        questions: [{student_id, submitted_at, points, right, answered}]."""
        return self.all(
            """
            SELECT sub.student_id, sub.submitted_at, COALESCE(SUM(g.points), 0) AS points,
                   COALESCE(SUM(g.correct), 0) AS right, COUNT(g.answered_at) AS answered
            FROM submissions sub
            LEFT JOIN game_answers g ON g.submission_id = sub.id
            WHERE sub.assignment_id = ?
              AND sub.attempt = (SELECT MAX(attempt) FROM submissions
                                 WHERE assignment_id = sub.assignment_id AND student_id = sub.student_id)
            GROUP BY sub.id
            """,
            (assignment_id,),
        )
