"""Game mode: one question at a time against the server's clock, game points for speed and streaks, the normal
score in results, and a leaderboard."""

import pytest

import myguro.services.games as games
from conftest import assign, error, login, make_activity, make_class

GAME_SECTIONS = [
    {"kind": "activity", "title": "Quiz", "questions": [
        {"type": "multiple_choice", "prompt": "Which originated in India?",
         "choices": ["Confucianism", "Hinduism", "Taoism"], "answer": 1, "points": 1},
        {"type": "true_false", "prompt": "Both originated in China.", "answer": False, "points": 1},
        {"type": "identification", "prompt": "Living by the Dao.", "answer": ["Taoism", "Daoism"], "points": 2},
    ]},
]


@pytest.fixture
def clock(monkeypatch):
    """The game's clock, moved by hand: clock["now"] += 5 is five seconds later."""
    time = {"now": 1_000_000.0}
    monkeypatch.setattr(games, "now", lambda: time["now"])
    return time


def setup_game(teacher, seconds=20):
    class_id, students = make_class(teacher)
    activity_id, _ = make_activity(teacher, sections=GAME_SECTIONS)
    assert teacher.put(f"/api/activities/{activity_id}/settings", json={"game_seconds": seconds}).status_code == 200
    return assign(teacher, activity_id, class_id), activity_id, students


def right_answer(question):
    """The right answer for a question as the student's screen shows it (choices are shuffled)."""
    if question["type"] == "multiple_choice":
        return question["choices"].index("Hinduism")
    return {"true_false": False, "identification": "taoism"}[question["type"]]


def play(student, assignment_id):
    return student.post(f"/api/play/{assignment_id}/next").get_json()["game"]


def send(student, assignment_id, question, answer):
    return student.post(f"/api/play/{assignment_id}/answer", json={"question_id": question["id"], "answer": answer})


def test_a_fast_right_answer_scores_more_and_the_class_score_counts_only_right_answers(teacher, clock):
    assignment_id, _, students = setup_game(teacher)
    fast, slow = login(students[0]["username"]), login(students[1]["username"])
    for student, seconds in ((fast, 1), (slow, 15)):
        for _ in range(3):
            question = play(student, assignment_id)["question"]
            clock["now"] += seconds
            game = send(student, assignment_id, question, right_answer(question)).get_json()["game"]
            assert game["result"]["right"] is True
        assert game["finished"] and game["right"] == 3 and game["streak"] == 3
    points = {student: student.get(f"/api/play/{assignment_id}").get_json()["game"]["points"] for student in (fast, slow)}
    assert points[fast] > points[slow] > 0

    # Results and the gradebook only see the real score: both got all 4 points.
    results = teacher.get(f"/api/assignments/{assignment_id}/results").get_json()
    assert [row["score"]["earned"] for row in results["students"] if row["status"] == "submitted"] == [4, 4]
    board = teacher.get(f"/api/assignments/{assignment_id}/leaderboard").get_json()["leaderboard"]
    assert [row["student_id"] for row in board["students"][:2]] == [students[0]["id"], students[1]["id"]]
    assert board["summary"]["finished"] == 2


def test_an_answer_after_the_time_is_not_answered_and_a_reload_keeps_the_clock(teacher, clock):
    assignment_id, _, students = setup_game(teacher, seconds=10)
    student = login(students[0]["username"])
    question = play(student, assignment_id)["question"]
    clock["now"] += 4
    again = play(student, assignment_id)["question"]  # a reload or double tap: the same question, less time
    assert again["id"] == question["id"] and again["time_left"] == 6
    clock["now"] += 20
    result = send(student, assignment_id, question, right_answer(question)).get_json()["game"]["result"]
    assert result["in_time"] is False and result["right"] is False and result["points"] == 0
    assert error(send(student, assignment_id, question, right_answer(question))) == \
        "This question is no longer on your screen."


def test_a_game_is_answered_only_on_its_game_page(teacher, clock):
    assignment_id, _, students = setup_game(teacher)
    student = login(students[0]["username"])
    assert error(student.post(f"/api/my-activities/{assignment_id}/submit", json={"answers": {}})) == \
        "This activity is a game. Play it from My activities."
    assert student.get(f"/my-activities/{assignment_id}").headers["Location"].endswith(f"/play/{assignment_id}")


def test_short_answers_and_started_games_cannot_change(teacher, clock):
    activity_id, _ = make_activity(teacher)  # the sample sheet has a short answer
    assert error(teacher.put(f"/api/activities/{activity_id}/settings", json={"game_seconds": 20})) == \
        "A game can't have short answer questions. Remove them, or play it as a sheet."
    assert error(teacher.put(f"/api/activities/{activity_id}/settings", json={"game_seconds": 15})) == \
        "Choose how many seconds each question has."

    assignment_id, game_id, students = setup_game(teacher)
    play(login(students[0]["username"]), assignment_id)
    assert error(teacher.put(f"/api/activities/{game_id}/settings", json={"game_seconds": None})) == \
        "Students already started this activity, so it can't be changed to or from a game."


def test_only_the_students_and_teacher_of_the_game_see_it(teacher, other_teacher, clock):
    assignment_id, _, students = setup_game(teacher)
    assert other_teacher.get(f"/api/assignments/{assignment_id}/leaderboard").status_code == 404
    outside = make_class(other_teacher, name="Grade 9 - Bonifacio", section="Bonifacio")[1]
    assert login(outside[0]["username"]).get(f"/api/play/{assignment_id}").status_code == 404
    assert login(students[0]["username"]).get(f"/api/play/{assignment_id}").status_code == 200
