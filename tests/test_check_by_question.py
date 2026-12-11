"""Check by question: one question for the whole class, the same typed answers grouped, saved for many at once."""

import pytest

from conftest import assign, error, login, make_activity, make_class


@pytest.fixture
def given(teacher):
    """(assignment id, question ids, students) after four students submitted."""
    class_id, students = make_class(teacher)
    activity_id, q = make_activity(teacher)
    assignment_id = assign(teacher, activity_id, class_id)
    answers = [  # identification (key Taoism / Daoism), fill in the blank (India, China), short answer
        {str(q[2]): "Taoizm", str(q[3]): ["India", "Chna"], str(q[4]): "Balance."},
        {str(q[2]): " taoizm", str(q[4]): "Harmony with nature."},
        {str(q[2]): "Confucianism"},
        {str(q[2]): "Taoism"},  # right: nothing to look at
    ]
    for student, sent in zip(students, answers):
        response = login(student["username"]).post(f"/api/my-activities/{assignment_id}/submit", json={"answers": sent})
        assert response.status_code == 200, response.get_json()
    return assignment_id, q, students


def answers_url(assignment_id, question_id):
    return f"/api/assignments/{assignment_id}/questions/{question_id}/answers"


def points_url(assignment_id, question_id):
    return f"/api/assignments/{assignment_id}/questions/{question_id}/points"


def test_questions_to_look_at_and_typed_answers_grouped(teacher, given):
    assignment_id, q, _ = given
    listed = teacher.get(f"/api/assignments/{assignment_id}/questions").get_json()["questions"]
    # multiple choice and true or false are never listed
    assert [(item["id"], item["number"], item["to_look_at"]) for item in listed] == [(q[2], 3, 3), (q[3], 4, 1), (q[4], 5, 2)]

    groups = teacher.get(answers_url(assignment_id, q[2])).get_json()["groups"]
    # "Taoizm" and " taoizm" are one group, close to the key, first; the right answer is not listed
    assert [(group["close"], len(group["students"]), group["points"]) for group in groups] == [(True, 2, 0), (False, 1, 0)]
    assert groups[1]["answer"] == "Confucianism"
    blanks = teacher.get(answers_url(assignment_id, q[3])).get_json()["groups"]
    assert blanks[0]["answer"] == ["India", "Chna"] and blanks[0]["close"] and blanks[0]["points"] == 1


def test_save_a_group_and_short_answers_with_one_log_entry(admin, teacher, given):
    assignment_id, q, students = given
    group = teacher.get(answers_url(assignment_id, q[2])).get_json()["groups"][0]
    changes = [{"submission_id": student["submission_id"], "points": 2} for student in group["students"]]
    assert teacher.put(points_url(assignment_id, q[2]), json={"changes": changes}).get_json() == {"saved": 2}
    assert len(teacher.get(answers_url(assignment_id, q[2])).get_json()["groups"]) == 1  # only Confucianism is left
    row = teacher.get(f"/api/assignments/{assignment_id}/students/{students[0]['id']}").get_json()["detail"]
    assert row["score"]["total"]["earned"] == 2 + 1  # the identification, now right, and one blank

    rows = teacher.get(answers_url(assignment_id, q[4])).get_json()["rows"]
    assert [row["points"] for row in rows] == [None, None]
    sent = {"changes": [{"submission_id": rows[0]["submission_id"], "points": 4, "feedback": "Good."}]}
    assert teacher.put(points_url(assignment_id, q[4]), json=sent).get_json() == {"saved": 1}
    assert teacher.put(points_url(assignment_id, q[4]), json=sent).get_json() == {"saved": 0}  # nothing changed
    rows = teacher.get(answers_url(assignment_id, q[4])).get_json()["rows"]
    assert (rows[1]["points"], rows[1]["feedback"]) == (4, "Good.")  # scored ones go last

    entries = [entry for entry in admin.get("/api/log?category=checking").get_json()["entries"]
               if entry["action"] == "checking.by_question"]
    assert [entry["summary"] for entry in entries] == ["Checked question 5 for 1 student.",
                                                       "Checked question 3 for 2 students."]


def test_refused_changes_save_nothing(teacher, other_teacher, given):
    assignment_id, q, _ = given
    group = teacher.get(answers_url(assignment_id, q[2])).get_json()["groups"][0]
    first = group["students"][0]["submission_id"]
    assert error(teacher.put(points_url(assignment_id, q[2]), json={"changes": []})) == "Nothing to save."
    # the second change is bad, so the first is not saved either
    bad = {"changes": [{"submission_id": first, "points": 2}, {"submission_id": first, "points": 9}]}
    assert error(teacher.put(points_url(assignment_id, q[2]), json=bad)) == "Points must be a whole number from 0 to 2."
    assert error(teacher.put(points_url(assignment_id, q[2]), json={"changes": [{"submission_id": 99999, "points": 1}]})) \
        == "Some answers changed since the page was loaded. Reload the page."
    assert teacher.get(answers_url(assignment_id, q[2])).get_json()["groups"][0]["points"] == 0
    assert teacher.get(answers_url(assignment_id, q[0])).status_code == 404  # multiple choice
    assert other_teacher.get(answers_url(assignment_id, q[2])).status_code == 404
    assert other_teacher.put(points_url(assignment_id, q[2]), json={"changes": [{"submission_id": first, "points": 2}]}).status_code == 404


def test_the_page_and_its_button(teacher, other_teacher, given):
    assignment_id = given[0]
    assert "Check by question" in teacher.get(f"/results/{assignment_id}").get_data(as_text=True)
    page = teacher.get(f"/results/{assignment_id}/questions").get_data(as_text=True)
    assert 'id="ai-tool-box"' in page  # copy the answers for an AI tool, paste its reply back
    assert other_teacher.get(f"/results/{assignment_id}/questions").status_code == 302
