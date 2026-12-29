"""Two timetables side by side: trading times, clashes on the way, and saving."""

from test_schedule_pages import add, give


def school(admin):
    """One teacher (PE) shared by two sections, on a timetable set by swaps so every place is known:
    12-A has ART, PE at Monday 1 and 2; 12-B has PE at Monday 1 and MATH at Monday 2."""
    a, b = add(admin, "sections", name="12-A"), add(admin, "sections", name="12-B")
    shared, art, math = (add(admin, "teachers", name=name) for name in ("Shared", "Art", "Math"))
    want = {(a, "ART"): (0, 0), (a, "PE"): (0, 1), (b, "PE"): (0, 0), (b, "MATH"): (0, 1)}
    for (section, subject), teacher in zip(want, (art, shared, shared, math)):
        give(admin, section, subject, teacher, 1)
    admin.post("/api/schedule/generate", json={"seed": 1})
    from myguro.database import get_db
    from app import app
    with app.app_context():
        db = get_db()
        # Away from the wanted places first, so no two classes are ever in the same one
        db.execute("UPDATE schedule_slots SET day = 4, period = CASE subject WHEN 'PE' THEN 4 ELSE 5 END")
        for (section, subject), (day, period) in want.items():
            db.execute("UPDATE schedule_slots SET day = ?, period = ? WHERE section_id = ? AND subject = ?", (day, period, section, subject))
        db.commit()
    return a, b, shared


def trade(admin, moves, views=(), save=False):
    cell = lambda view, day, period: {"view": view, "day": day, "period": period}
    return admin.post("/api/schedule/trade", json={"moves": [{"a": cell(*a), "b": cell(*b)} for a, b in moves],
                                                   "views": list(views), "save": save})


def places(admin, section):
    rows = admin.get(f"/api/schedule/sections/{section}/grid").get_json()["rows"]
    return {cell["subject"]: (day, period) for period, row in enumerate(rows) for day, cell in enumerate(row) if cell}


def test_two_sections_trade_times_and_nothing_is_saved_until_save(admin, teacher):
    a, b, _ = school(admin)
    moves = [((f"s:{a}", 0, 1), (f"s:{b}", 0, 0))]  # the shared teacher's PE of both sections
    answer = trade(admin, moves, (f"s:{a}", f"s:{b}")).get_json()
    assert answer["problems"] == [] and answer["saved"] is False
    first = answer["grids"][0]["rows"]
    assert first[0][0]["subject"] == "PE" and first[0][0]["changed"] and first[1][0]["subject"] == "ART"
    assert places(admin, a) == {"ART": (0, 0), "PE": (0, 1)}

    assert trade(admin, moves, save=True).get_json()["saved"] is True
    assert places(admin, a) == {"PE": (0, 0), "ART": (0, 1)}
    assert places(admin, b) == {"MATH": (0, 0), "PE": (0, 1)}
    assert trade(teacher, moves).status_code == 403


def test_a_clash_is_shown_refused_on_save_and_can_be_fixed_by_another_move(admin):
    a, b, shared = school(admin)
    clash = ((f"s:{a}", 0, 0), (f"s:{a}", 0, 1))  # inside one table: PE of 12-A goes to the time of PE of 12-B
    answer = trade(admin, [clash], (f"s:{a}", f"t:{shared}")).get_json()
    assert answer["problems"] and answer["grids"][0]["rows"][0][0]["clash"]
    assert trade(admin, [clash], save=True).status_code == 400
    assert places(admin, a) == {"ART": (0, 0), "PE": (0, 1)}
    # Then 12-B's PE moves to a free time (a free cell of the other table only gives its time)
    fixed = [clash, ((f"s:{b}", 0, 0), (f"s:{a}", 1, 0))]
    assert trade(admin, fixed, save=True).status_code == 200
    assert places(admin, a)["PE"] == (0, 0) and places(admin, b) == {"MATH": (0, 1), "PE": (1, 0)}


def test_moves_from_a_teachers_timetable_and_bad_moves(admin):
    a, b, shared = school(admin)
    assert trade(admin, [((f"t:{shared}", 0, 1), (f"t:{shared}", 0, 0))], save=True).status_code == 200
    assert places(admin, a)["PE"] == (0, 0) and places(admin, b)["PE"] == (0, 1)
    for move in (((f"s:{a}", 0, 0), (f"s:{b}", 0, 0)),  # the same time
                 ((f"s:{a}", 3, 3), (f"s:{b}", 2, 2)),  # both free
                 (("x:1", 0, 0), (f"s:{b}", 0, 1)), ((f"s:{a}", 9, 0), (f"s:{b}", 0, 1))):
        assert trade(admin, [move]).status_code == 400, move
    assert trade(admin, [], save=True).status_code == 400


def test_a_period_that_was_not_placed_goes_in_with_the_other_moves(admin):
    a, b, shared = school(admin)
    give(admin, a, "ART", shared, 1)  # ART of 12-A changes teacher, so it leaves the timetable
    put = {"place": {"section_id": a, "subject": "ART"}, "day": 0, "period": 0}

    def send(*moves, save=False):
        return admin.post("/api/schedule/trade", json={"moves": list(moves), "views": [f"s:{a}", f"t:{shared}"], "save": save})

    missing = send().get_json()["missing"]
    assert [(m["section_id"], m["subject"], m["count"]) for m in missing] == [(a, "ART", 1)]
    tried = send(put).get_json()  # the shared teacher is in 12-B then: shown, but it can not be saved
    assert tried["missing"] == [] and tried["problems"] and tried["grids"][0]["rows"][0][0]["clash"]
    assert send(put, save=True).status_code == 400
    assert send({**put, "period": 1}).status_code == 400 and send(put, put).status_code == 400  # not free; none left
    assert send({**put, "period": 2}, save=True).status_code == 200
    assert places(admin, a) == {"PE": (0, 1), "ART": (0, 2)} and admin.get("/api/schedule").get_json()["missing"] == []
