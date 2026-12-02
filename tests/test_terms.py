"""Terms of a school year: the admin sets them, work given to a class goes into a term, and the gradebook, the
Activities list and the student's pages can show one term."""

import io
from datetime import timedelta

from openpyxl import load_workbook

from conftest import assign, error, login, make_activity, make_class
from myguro.config import school_today


def day(offset):
    return (school_today() + timedelta(days=offset)).isoformat()


def set_terms(admin, terms):
    """Replace the year's terms (the DepEd ones may be there) with [(name, first day offset, last day offset)].
    Returns {name: id}."""
    for term in admin.get("/api/terms").get_json()["terms"]:
        assert admin.delete(f"/api/terms/{term['id']}").status_code == 200
    ids = {}
    for name, start, end in terms:
        response = admin.post("/api/terms", json={"name": name, "start_day": day(start), "end_day": day(end)})
        assert response.status_code == 201, response.get_json()
        ids[name] = next(term["id"] for term in response.get_json()["terms"] if term["name"] == name)
    return ids


# Term 1 ended yesterday's week, Term 2 has today, Term 3 comes after a break
TERMS = [("Term 1", -90, -10), ("Term 2", -9, 30), ("Term 3", 40, 120)]


def test_admin_sets_the_terms(admin, teacher):
    ids = set_terms(admin, TERMS)
    data = teacher.get("/api/terms").get_json()
    assert [term["name"] for term in data["terms"]] == ["Term 1", "Term 2", "Term 3"]
    assert data["current_id"] == data["default_id"] == ids["Term 2"]

    post = lambda **body: error(admin.post("/api/terms", json={"name": "Q", "start_day": day(200),
                                                                "end_day": day(210), **body}))
    assert post(name=" ") == "Type the name of the term."
    assert post(name="term 2") == "There is already a term named term 2."
    assert post(end_day=day(190)) == "The end date cannot be before the start date."
    assert post(start_day=day(100)) == f"The days overlap with Term 3 ({day(40)} to {day(120)})."
    renamed = admin.put(f"/api/terms/{ids['Term 3']}", json={"name": "Third", "start_day": day(40), "end_day": day(130)})
    assert renamed.status_code == 200 and renamed.get_json()["terms"][2]["name"] == "Third"
    assert teacher.post("/api/terms", json={"name": "X", "start_day": day(300), "end_day": day(310)}).status_code == 403
    log = admin.get("/api/log", query_string={"q": "term"}).get_json()["entries"]
    assert log[0]["summary"] == f"Changed the term Term 3 to Third ({day(40)} to {day(130)})."


def test_given_work_goes_into_todays_term_and_can_be_moved(admin, teacher):
    ids = set_terms(admin, TERMS)
    class_id, _ = make_class(teacher)
    activity_id, _ = make_activity(teacher)
    assign(teacher, activity_id, class_id)
    term_of = lambda: next(item["assignment"]["term_id"] for item in teacher.get(
        f"/api/activities/{activity_id}/assignments").get_json()["classes"] if item["id"] == class_id)
    assert term_of() == ids["Term 2"]
    # Saving without a term keeps it; the teacher can move it, or take it out of every term
    assign(teacher, activity_id, class_id, opened=False)
    assert term_of() == ids["Term 2"]
    assign(teacher, activity_id, class_id, opened=False, term_id=ids["Term 1"])
    assert term_of() == ids["Term 1"]
    assign(teacher, activity_id, class_id, opened=False, term_id=None)
    assert term_of() is None
    response = teacher.put(f"/api/activities/{activity_id}/assignments",
                           json={"assignments": [{"class_id": class_id, "term_id": 99999}]})
    assert error(response) == "Choose a term from the list."
    # Deleting a term keeps the work, with no term
    assign(teacher, activity_id, class_id, opened=False, term_id=ids["Term 1"])
    admin.delete(f"/api/terms/{ids['Term 1']}")
    assert term_of() is None


def test_work_given_in_a_break_goes_into_the_next_term(admin, teacher):
    ids = set_terms(admin, [("Term 1", -60, -1), ("Term 2", 1, 60)])
    assert teacher.get("/api/terms").get_json()["current_id"] is None
    class_id, _ = make_class(teacher)
    activity_id, _ = make_activity(teacher)
    assign(teacher, activity_id, class_id)
    listed = teacher.get("/api/activities").get_json()["activities"][0]
    assert listed["given_to"][0]["term_id"] == ids["Term 2"]


def test_gradebook_and_record_show_one_term(admin, teacher):
    ids = set_terms(admin, TERMS)
    class_id, students = make_class(teacher)
    first, q = make_activity(teacher, title="First quiz")
    second, _ = make_activity(teacher, title="Second quiz")
    assign(teacher, first, class_id, term_id=ids["Term 1"])
    second_assignment = assign(teacher, second, class_id)  # Term 2
    teacher.put(f"/api/assignments/{second_assignment}/release", json={"released": True})

    titles = lambda term: [activity["title"] for activity in teacher.get(
        f"/api/classes/{class_id}/gradebook", query_string={"term": term}).get_json()["activities"]]
    assert titles("all") == ["First quiz", "Second quiz"]
    assert titles(ids["Term 1"]) == ["First quiz"] and titles(ids["Term 2"]) == ["Second quiz"]
    assert titles("none") == []
    assert error(teacher.get(f"/api/classes/{class_id}/gradebook?term=abc")) == "Choose a term from the list."
    excel = teacher.get(f"/classes/{class_id}/gradebook.xlsx?term={ids['Term 2']}")
    assert "Philosophy - Term 2.xlsx" in excel.headers["Content-Disposition"]
    sheet = load_workbook(io.BytesIO(excel.data)).active
    assert f"Term 2 ({day(-9)} to {day(30)})" in sheet["A2"].value

    student = login(students[0]["username"])
    student.post(f"/api/my-activities/{second_assignment}/submit", json={"answers": {str(q[0]): 1}})
    assert {item["title"]: item["term_id"] for item in student.get("/api/my-activities").get_json()["activities"]} == {
        "First quiz": ids["Term 1"], "Second quiz": ids["Term 2"]}
    record = student.get("/api/my-record", query_string={"term": ids["Term 1"]}).get_json()["record"]
    assert record["given"] == 1 and record["done"] == 0 and record["term"]["name"] == "Term 1"
    record = student.get("/api/my-record", query_string={"term": ids["Term 2"]}).get_json()["record"]
    assert record["given"] == 1 and record["done"] == 1
    assert student.get("/api/my-record").get_json()["record"]["given"] == 2
