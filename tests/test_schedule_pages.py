"""The schedule generator in the app: the admin enters the data, builds, swaps and publishes; a teacher sees only their own."""

from conftest import login


def add(admin, path, **body):
    response = admin.post(f"/api/schedule/{path}", json=body)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["id"]


def give(admin, section_id, subject, teacher_id, per_week):
    response = admin.put("/api/schedule/assignments", json={
        "section_id": section_id, "subject": subject, "teacher_id": teacher_id, "per_week": per_week})
    assert response.status_code == 200, response.get_json()
    return response.get_json()["id"]


def setup(admin):
    """Two sections and three teachers (the first is linked to the sample account `ecruz`)."""
    teacher_account = next(a["id"] for a in admin.get("/api/schedule").get_json()["accounts"] if a["username"] == "ecruz")
    one = add(admin, "sections", name="12-A", grade="12", room="101")
    two = add(admin, "sections", name="12-B", grade="12", room="102")
    t1 = add(admin, "teachers", name="Teacher One", user_id=teacher_account)
    t2 = add(admin, "teachers", name="Teacher Two")
    t3 = add(admin, "teachers", name="Teacher Three")
    for section in (one, two):
        give(admin, section, "MATH", t1, 5)
        give(admin, section, "sci", t2, 5)
        give(admin, section, "ENG", t3, 4)
    return one, two, t1, t2, t3


def test_only_the_admin_enters_the_schedule(admin, teacher, supervisor):
    assert admin.get("/schedule").status_code == 200
    for client in (teacher, supervisor):
        assert client.get("/api/schedule").status_code == 403
        assert client.post("/api/schedule/sections", json={"name": "X"}).status_code == 403
        assert client.post("/api/schedule/generate", json={}).status_code == 403
    assert teacher.get("/schedule").status_code == 302  # sent back to their own dashboard
    assert teacher.get("/my-schedule").status_code == 200 and admin.get("/my-schedule").status_code == 302


def test_sections_teachers_and_subjects_are_checked(admin):
    one, _, t1, _, _ = setup(admin)
    assert admin.post("/api/schedule/sections", json={"name": "12-a"}).status_code == 400  # same name, other capitals
    assert admin.post("/api/schedule/sections", json={"name": ""}).status_code == 400
    assert admin.post("/api/schedule/teachers", json={"name": "X", "blocked": [[9, 0]]}).status_code == 400
    assert admin.post("/api/schedule/teachers", json={"name": "Y", "user_id": 99999}).status_code == 400
    duplicate_link = admin.get("/api/schedule").get_json()["teachers"][0]["user_id"]
    assert admin.post("/api/schedule/teachers", json={"name": "Z", "user_id": duplicate_link}).status_code == 400
    assert admin.put("/api/schedule/assignments", json={"section_id": one, "subject": "MATH", "teacher_id": t1,
                                                        "per_week": 99}).status_code == 400
    assert admin.delete(f"/api/schedule/teachers/{t1}").status_code == 400  # still has subjects
    overview = admin.get("/api/schedule").get_json()
    assert {a["subject"] for a in overview["assignments"]} == {"MATH", "SCI", "ENG"}  # "sci" was kept in capitals


def test_building_places_every_period_and_a_teacher_is_never_double_booked(admin):
    one, two, t1, t2, t3 = setup(admin)
    answer = admin.post("/api/schedule/generate", json={"seed": 1}).get_json()
    assert answer["placed"] == 2 * 14 and answer["unplaced"] == []
    overview = admin.get("/api/schedule").get_json()
    assert overview["built"] and not overview["published"] and overview["problems"] == []
    grid = admin.get(f"/api/schedule/sections/{one}/grid").get_json()
    taught = [cell for row in grid["rows"] for cell in row if cell]
    assert len(taught) == 14 and grid["title"] == "12-A" and "Room 101" in grid["details"]
    teacher_grid = admin.get(f"/api/schedule/teachers/{t1}/grid").get_json()
    assert sum(1 for row in teacher_grid["rows"] for cell in row if cell) == 10  # MATH in two sections


def test_a_blocked_period_is_kept_free(admin):
    one, two, t1, _, _ = setup(admin)
    blocked = [[day, 0] for day in range(5)]
    admin.put(f"/api/schedule/teachers/{t1}", json={"name": "Teacher One", "blocked": blocked,
                                                    "user_id": admin.get("/api/schedule").get_json()["teachers"][0]["user_id"]})
    admin.post("/api/schedule/generate", json={"seed": 2})
    grid = admin.get(f"/api/schedule/teachers/{t1}/grid").get_json()
    assert not any(grid["rows"][0])  # nothing in the first period on any day


def test_a_teacher_sees_only_their_own_schedule_and_only_once_published(admin, teacher):
    setup(admin)
    assert teacher.get("/api/my-schedule").get_json() == {"available": False}  # nothing built
    admin.post("/api/schedule/generate", json={"seed": 1})
    assert teacher.get("/api/my-schedule").get_json() == {"available": False}  # built, not published
    assert admin.put("/api/schedule/published", json={"published": True}).status_code == 200
    mine = teacher.get("/api/my-schedule").get_json()
    assert mine["available"] and sum(1 for row in mine["rows"] for cell in row if cell) == 10
    assert {cell["subject"] for row in mine["rows"] for cell in row if cell} == {"MATH"}  # no one else's classes
    other = login("rdiaz")  # a teacher account that is not linked to any schedule teacher
    assert other.get("/api/my-schedule").get_json() == {"available": False}
    admin.put("/api/schedule/published", json={"published": False})
    assert teacher.get("/api/my-schedule").get_json() == {"available": False}


def test_building_again_unpublishes_and_publishing_needs_a_timetable(admin):
    setup(admin)
    assert admin.put("/api/schedule/published", json={"published": True}).status_code == 400
    admin.post("/api/schedule/generate", json={"seed": 1})
    admin.put("/api/schedule/published", json={"published": True})
    admin.post("/api/schedule/generate", json={"seed": 2})
    assert admin.get("/api/schedule").get_json()["published"] is False


def test_a_swap_moves_two_periods_and_a_double_booking_is_refused(admin):
    one, two, t1, t2, t3 = setup(admin)
    admin.post("/api/schedule/generate", json={"seed": 1})
    grid = admin.get(f"/api/schedule/sections/{one}/grid").get_json()
    cells = [(day, period) for period, row in enumerate(grid["rows"]) for day, cell in enumerate(row) if cell]
    # The first pair that may be swapped: which one that is depends on the timetable that was built
    first, second = next((a, b) for a in cells for b in cells if a < b and grid["rows"][a[1]][a[0]] != grid["rows"][b[1]][b[0]]
                         and admin.post("/api/schedule/swap", json={"section_id": one, "a": a, "b": b}).status_code == 200)
    before = {(d, p): grid["rows"][p][d] for d, p in (first, second)}
    after = admin.get(f"/api/schedule/sections/{one}/grid").get_json()
    assert after["rows"][second[1]][second[0]] == before[first] and after["rows"][first[1]][first[0]] == before[second]
    # Both periods free is not a swap, and the same period twice is refused
    assert admin.post("/api/schedule/swap", json={"section_id": one, "a": list(first), "b": list(first)}).status_code == 400

    # Put section 12-B's class of the same teacher into the period 12-A's teacher is busy in
    busy = admin.get(f"/api/schedule/teachers/{t1}/grid").get_json()
    other_grid = admin.get(f"/api/schedule/sections/{two}/grid").get_json()
    other_cells = [(d, p) for p, row in enumerate(other_grid["rows"]) for d, cell in enumerate(row) if cell]
    clash = next(((d, p), (d2, p2)) for (d, p) in other_cells for (d2, p2) in other_cells
                 if other_grid["rows"][p][d]["teacher"] == "Teacher One" and (d2, p2) != (d, p)
                 and busy["rows"][p2][d2] is not None and other_grid["rows"][p2][d2]["teacher"] != "Teacher One"
                 and other_grid["rows"][p2][d2] is not None)
    refused = admin.post("/api/schedule/swap", json={"section_id": two, "a": list(clash[0]), "b": list(clash[1])})
    assert refused.status_code == 400 and "Teacher One" in refused.get_json()["error"]


def test_the_schedule_log_never_holds_a_teacher_name(admin):
    setup(admin)
    admin.post("/api/schedule/generate", json={"seed": 1})
    text = str(admin.get("/api/log?q=schedule&per_page=100").get_json())
    assert "schedule.teacher_added" in text and "Teacher One" not in text and "Teacher Two" not in text


def test_all_timetables_at_once_are_the_same_as_each_one(admin, teacher):
    one, two, *teachers = setup(admin)
    admin.post("/api/schedule/generate", json={"seed": 1})
    for by, ids in (("sections", {one, two}), ("teachers", set(teachers))):
        grids = admin.get(f"/api/schedule/grids/{by}").get_json()["grids"]
        assert {grid["id"] for grid in grids} == ids
        for grid in grids:
            assert admin.get(f"/api/schedule/{by}/{grid.pop('id')}/grid").get_json() == grid
    assert admin.get("/api/schedule/grids/rooms").status_code == 404
    assert teacher.get("/api/schedule/grids/sections").status_code == 403


def test_sessions_a_day_are_saved_and_keep_the_built_timetable(admin):
    one, _, t1, *_ = setup(admin)
    admin.post("/api/schedule/generate", json={"seed": 1})
    body = {"section_id": one, "subject": "MATH", "teacher_id": t1, "per_week": 5}
    assert admin.put("/api/schedule/assignments", json={**body, "per_day": 7}).status_code == 400
    assert admin.put("/api/schedule/assignments", json={**body, "per_week": 6, "per_day": 1}).status_code == 400  # 5 days
    assert admin.put("/api/schedule/assignments", json={**body, "per_day": 5}).status_code == 200
    data = admin.get("/api/schedule").get_json()
    assert next(a["per_day"] for a in data["assignments"] if a["section_id"] == one and a["subject"] == "MATH") == 5
    assert any("days a week, it should be on 1" in line for line in data["problems"])  # its periods are still there
    admin.post("/api/schedule/generate", json={"seed": 1})
    rows = admin.get(f"/api/schedule/sections/{one}/grid").get_json()["rows"]
    assert len({day for row in rows for day, cell in enumerate(row) if cell and cell["subject"] == "MATH"}) == 1


def test_the_admin_chooses_the_days_of_a_subject(admin):
    one, _, t1, *_ = setup(admin)
    body = {"section_id": one, "subject": "MATH", "teacher_id": t1, "per_week": 5}

    def put(**changes):
        return admin.put("/api/schedule/assignments", json={**body, **changes}).status_code

    def days():
        found = next(a for a in admin.get("/api/schedule").get_json()["assignments"] if a["section_id"] == one and a["subject"] == "MATH")
        return found["days"], found["days_must"]

    assert put(days=[1], days_must=True) == 200 and days() == ([1], True)
    admin.post("/api/schedule/generate", json={"seed": 1})
    rows = admin.get(f"/api/schedule/sections/{one}/grid").get_json()["rows"]
    assert {day for row in rows for day, cell in enumerate(row) if cell and cell["subject"] == "MATH"} == {1}
    assert put() == 200 and days() == ([1], True)  # days not sent: kept
    assert put(days=[3, 0], days_must=False) == 200 and days() == ([0, 3], False)
    assert put(days=[0, 1, 2, 3, 4]) == 200 and days() == ([], True)  # every day = any day
    for wrong in ({"days": [5]}, {"days": "Mon"}, {"days": [0], "per_week": 7}, {"days": [0], "per_day": 2}):
        assert put(**wrong) == 400, wrong
    answer = admin.put("/api/schedule/assignments", json={**body, "per_week": 2, "per_day": 1, "days": [0]}).get_json()
    assert "needs 2 days, but only 1 can be used" in answer["error"]


def test_the_admin_chooses_the_periods_of_a_subject(admin):
    one, _, t1, *_ = setup(admin)
    body = {"section_id": one, "subject": "MATH", "teacher_id": t1, "per_week": 5}
    put = lambda **changes: admin.put("/api/schedule/assignments", json={**body, **changes}).status_code
    assert put(periods=[1, 0]) == 200
    admin.post("/api/schedule/generate", json={"seed": 1})
    rows = admin.get(f"/api/schedule/sections/{one}/grid").get_json()["rows"]
    places = [(day, period) for period, row in enumerate(rows) for day, cell in enumerate(row) if cell and cell["subject"] == "MATH"]
    assert len(places) == 5 and {period for _, period in places} <= {0, 1}
    swap = admin.post("/api/schedule/swap", json={"section_id": one, "a": places[0], "b": [places[0][0], 5]})
    assert swap.status_code == 400  # a swap can not move it to another period
    assert put() == 200
    found = next(a for a in admin.get("/api/schedule").get_json()["assignments"] if a["section_id"] == one and a["subject"] == "MATH")
    assert found["periods"] == [0, 1]  # periods not sent: kept
    for wrong in ({"periods": [6]}, {"periods": 1}, {"periods": [0], "days": [0, 1]}, {"periods": [0], "per_day": 2}):
        assert put(**wrong) == 400, wrong
    assert put(periods=list(range(6))) == 200


def test_students_have_no_gaps_unless_the_admin_allows_them(admin):
    one, _, t1, *_ = setup(admin)
    assert admin.get("/api/schedule").get_json()["rules"]["no_student_gaps"] is True
    admin.post("/api/schedule/generate", json={"seed": 1})
    assert not [line for line in admin.get("/api/schedule").get_json()["problems"] if "free period" in line]

    def week():
        return admin.get(f"/api/schedule/sections/{one}/grid").get_json()["rows"]

    # Moving the first lesson of a day to the last period leaves a gap
    rows = week()
    day = next(day for day in range(5) if rows[0][day] and rows[1][day] and not rows[5][day] and not rows[4][day])
    swap = {"section_id": one, "a": [day, 0], "b": [day, 5]}
    assert admin.post("/api/schedule/swap", json=swap).status_code == 400

    # A subject only in periods 1 and 3 on one day, with nothing for period 2: impossible, so the timetable stays
    lonely = add(admin, "sections", name="12-C")
    admin.put("/api/schedule/assignments", json={"section_id": lonely, "subject": "ART", "teacher_id": t1, "per_week": 2,
                                                 "per_day": 2, "days": [0], "periods": [0, 2]})
    refused = admin.post("/api/schedule/generate", json={"seed": 1})
    assert refused.status_code == 400 and "12-C" in refused.get_json()["error"] and week() == rows
    rules = {"max_gap": 2, "max_per_day": None, "no_student_gaps": False}
    assert admin.put("/api/schedule/rules", json=rules).status_code == 200
    assert admin.get("/api/schedule").get_json()["rules"]["no_student_gaps"] is False
    assert admin.post("/api/schedule/generate", json={"seed": 1}).status_code == 200


def test_a_load_that_can_not_fit_says_which_teacher_and_keeps_the_timetable(admin):
    one, _, t1, *_ = setup(admin)
    admin.post("/api/schedule/generate", json={"seed": 1})
    before = admin.get(f"/api/schedule/teachers/{t1}/grid").get_json()
    third = add(admin, "sections", name="12-C")
    give(admin, third, "ART", t1, 25)  # with 10 periods of MATH that is 35 of 30
    answer = admin.post("/api/schedule/generate", json={"seed": 1})
    assert answer.status_code == 400
    assert "Teacher One: A teacher has 35 periods a week to teach but only 30 are open." in answer.get_json()["error"]
    assert admin.get(f"/api/schedule/teachers/{t1}/grid").get_json() == before


def test_a_teachers_subjects_are_edited_with_the_teacher(admin):
    one, two, t1, t2, _ = setup(admin)
    admin.put("/api/schedule/assignments", json={"section_id": one, "subject": "MATH", "teacher_id": t1, "per_week": 5,
                                                 "per_day": 2, "days": [0, 1, 2], "days_must": True})

    def save(*loads, **more):
        loads = [dict(zip(("section_id", "subject", "per_week", "take"), item)) for item in loads]
        return admin.put(f"/api/schedule/teachers/{t1}", json={"name": "Teacher One", "loads": loads, **more})

    def has(teacher_id):
        return {(a["section_id"], a["subject"]): a for a in admin.get("/api/schedule").get_json()["assignments"]
                if a["teacher_id"] == teacher_id}

    # MATH of 12-A gets fewer periods and keeps its days, MATH of 12-B goes, ART is new
    assert save((one, "math", 4), (two, "ART", 2)).status_code == 200
    assert {key: a["per_week"] for key, a in has(t1).items()} == {(one, "MATH"): 4, (two, "ART"): 2}
    assert has(t1)[(one, "MATH")]["days"] == [0, 1, 2] and has(t1)[(one, "MATH")]["per_day"] == 2
    # Teacher Two's SCI only moves when it is asked for, and a refused save changes nothing
    refused = save((one, "SCI", 5), name="Changed")
    assert refused.status_code == 400 and "SCI" in refused.get_json()["error"]
    assert "Changed" not in admin.get("/api/schedule").get_data(as_text=True) and len(has(t1)) == 2
    assert save((one, "SCI", 5, True)).status_code == 200
    assert set(has(t1)) == {(one, "SCI")} and set(has(t2)) == {(two, "SCI")}
    assert save((one, "SCI", 5), (one, "sci", 1)).status_code == 400  # twice
    assert save((one, "SCI", None)).status_code == 400
    # Without a list the subjects stay
    assert admin.put(f"/api/schedule/teachers/{t1}", json={"name": "Teacher One"}).status_code == 200 and has(t1)


def test_a_sections_subjects_are_edited_with_the_section(admin):
    one, _, t1, t2, _ = setup(admin)

    def save(*loads, name="12-A"):
        loads = [dict(zip(("subject", "teacher_id", "per_week"), item)) for item in loads]
        return admin.put(f"/api/schedule/sections/{one}", json={"name": name, "loads": loads})

    def has():
        return {a["subject"]: (a["teacher_id"], a["per_week"]) for a in admin.get("/api/schedule").get_json()["assignments"]
                if a["section_id"] == one}

    total = len(admin.get("/api/schedule").get_json()["assignments"])
    # MATH goes to Teacher Two, SCI has fewer periods, ENG goes, ART is new; the other section keeps its subjects
    assert save(("MATH", t2, 5), ("SCI", t2, 3), ("art", t1, 2)).status_code == 200
    assert has() == {"MATH": (t2, 5), "SCI": (t2, 3), "ART": (t1, 2)}
    assert len(admin.get("/api/schedule").get_json()["assignments"]) == total
    for bad in (("PE", None, 2), ("PE", 9999, 2), ("PE", t1, 31)):
        assert save(bad, name="Changed").status_code in (400, 404), bad
    assert len(has()) == 3 and "Changed" not in admin.get("/api/schedule").get_data(as_text=True)
    new = add(admin, "sections", name="12-C", loads=[{"subject": "PE", "teacher_id": t1, "per_week": 2}])
    assert any(a["section_id"] == new for a in admin.get("/api/schedule").get_json()["assignments"])


def test_a_period_that_was_not_placed_is_put_in_a_free_one_by_hand(admin):
    one, _, t1, *_ = setup(admin)
    admin.post("/api/schedule/generate", json={"seed": 1})
    assert admin.get("/api/schedule").get_json()["missing"] == []
    new = add(admin, "teachers", name="Teacher Four")
    give(admin, one, "ART", new, 1)
    assert [(m["subject"], m["count"]) for m in admin.get("/api/schedule").get_json()["missing"]] == [("ART", 1)]
    rows = admin.get(f"/api/schedule/sections/{one}/grid").get_json()["rows"]
    day = next(day for day in range(5) if rows[0][day] and not rows[5][day] and not rows[4][day])
    end = next(period for period in range(6) if not any(rows[p][day] for p in range(period, 6)))

    def place(period, subject="ART"):
        return admin.post("/api/schedule/place", json={"section_id": one, "subject": subject, "day": day, "period": period})

    assert place(0).status_code == 400 and place(end, "MATH").status_code == 400  # not free; nothing of MATH is missing
    if end < 5:
        assert place(5).status_code == 400  # would leave a gap
    assert place(end).status_code == 200
    assert admin.get(f"/api/schedule/sections/{one}/grid").get_json()["rows"][end][day]["subject"] == "ART"
    assert admin.get("/api/schedule").get_json()["missing"] == [] and place(end).status_code == 400


def test_days_and_periods_are_added_and_removed_and_the_rest_moves_with_them(admin):
    one, _, t1, *_ = setup(admin)
    admin.put(f"/api/schedule/teachers/{t1}", json={"name": "Teacher One", "blocked": [[0, 0], [4, 5]]})
    math = {"section_id": one, "subject": "MATH", "teacher_id": t1, "per_week": 5, "days": [], "periods": [5]}
    admin.post("/api/schedule/generate", json={"seed": 1})
    before = admin.get("/api/schedule").get_json()
    times = [{"start": start, "end": end, "was": was} for was, (start, end) in enumerate(before["week"]["times"])]

    def save(days, periods, **more):
        return admin.put("/api/schedule/week", json={"days": days, "periods": periods, **more})

    # A Saturday and an early period, written last: the periods are sorted, and every class keeps its own time
    early = {"start": "05:00", "end": "05:50", "was": None}
    rows = admin.get(f"/api/schedule/sections/{one}/grid").get_json()["rows"]
    assert save([0, 1, 2, 3, 4, 5], [*times, early]).get_json() == {"saved": True, "lost": 0}
    grid = admin.get(f"/api/schedule/sections/{one}/grid").get_json()
    assert grid["days"][-1] == "Saturday" and grid["periods"][0]["label"] == "5:00 - 5:50"
    assert grid["rows"] == [[None] * 6] + [[*row, None] for row in rows]
    assert next(t["blocked"] for t in admin.get("/api/schedule").get_json()["teachers"] if t["id"] == t1) == [[0, 1], [4, 6]]
    assert admin.post("/api/schedule/generate", json={"seed": 1}).get_json()["unplaced"] == []

    # Without Monday the classes there leave the timetable, but only after a yes
    now = [{"start": start, "end": end, "was": was} for was, (start, end) in enumerate(admin.get("/api/schedule").get_json()["week"]["times"])]
    admin.put("/api/schedule/published", json={"published": True})
    asked = save([1, 2, 3, 4, 5], now).get_json()
    assert not asked["saved"] and asked["lost"] and admin.get("/api/schedule").get_json()["days"][0] == "Monday"
    assert save([1, 2, 3, 4, 5], now, sure=True).get_json()["saved"]
    after = admin.get("/api/schedule").get_json()
    assert after["days"][0] == "Tuesday" and not after["published"]
    assert sum(item["count"] for item in after["missing"]) == asked["lost"]

    # Refused: a subject with no period left, wrong hours, no day
    assert admin.put("/api/schedule/assignments", json=math).status_code == 200
    assert save([1, 2, 3, 4, 5], [p for p in now if p["was"] != 5], sure=True).status_code == 400
    assert save([], now).status_code == 400 and save([0], []).status_code == 400
    assert save([0], [{"start": "07:00", "end": "08:00"}, {"start": "07:30", "end": "08:30"}]).status_code == 400
    assert save([0], [{"start": "08:00", "end": "07:00"}]).status_code == 400


def test_only_the_admin_changes_the_class_hours(teacher):
    assert teacher.put("/api/schedule/week", json={}).status_code == 403
