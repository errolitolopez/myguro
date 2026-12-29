"""Importing the schedule from the Excel form: checking the file, replacing the data, building, and downloading it again."""

import io

from openpyxl import load_workbook

from myguro.domain.schedule_week import Week
from myguro.schedule_excel import schedule_xlsx_bytes


def rows(**changes):
    """A small school: a strand rule, a rule for one section, a teacher limit and an "all sections" subject."""
    sheets = {
        "load": [
            {"teacher": "Cruz", "subject": "Capstone", "grade": 12, "count": 2, "per_week": 4, "sections": "12-A, 12- b"},
            {"subject": "Research", "grade": 12, "count": 1, "per_week": 5, "sections": "12-A"},  # Cruz again
            {"teacher": "REYES", "subject": "PEH", "grade": 12, "count": 2, "per_week": 2, "sections": "ALL GRADE 12 SECTIONS", "per_day": 2}],
        "sections": [
            {"section": "12-A", "grade": 12, "strand": "STEM", "room": 101, "adviser": "Cruz, Ana", "subjects": "CAPSTONE, RESEARCH, PEH"},
            {"section": "12-B", "grade": 12, "strand": "HUMSS", "room": 102, "subjects": "CAPSTONE, PEH"}],
        "limits": [{"teacher": "REYES", "day3": "6", "day4": "4-6", "username": "ecruz"}],
        "rules": [{"target": "HUMSS", "subject": "PEH", "days": "Thu, Fri", "mode": "Must"},
                  {"target": "12-A", "subject": "CAPSTONE", "days": "Mon to Wed", "mode": "Prefer"},
                  {"target": "12-A", "subject": "RESEARCH", "periods": "1, 2"}],  # any day, only the first two periods
    }
    return {**sheets, **changes}


def send(client, content, dry_run=False):
    return client.post("/api/schedule/import", content_type="multipart/form-data",
                       data={"file": (io.BytesIO(content), "schedule.xlsx"), "dry_run": "1" if dry_run else "0"})


def test_only_the_admin_imports_and_downloads(teacher):
    assert send(teacher, schedule_xlsx_bytes(rows())).status_code == 403
    assert teacher.get("/schedule/data.xlsx").status_code == 302


def test_checking_saves_nothing_and_importing_replaces_everything(admin):
    admin.post("/api/schedule/sections", json={"name": "OLD"})
    checked = send(admin, schedule_xlsx_bytes(rows()), dry_run=True).get_json()
    assert checked["errors"] == [] and checked["built"] is None
    assert checked["summary"]["periods"] == 17 and checked["summary"]["not_linked"] == ["CRUZ"]
    assert [s["name"] for s in admin.get("/api/schedule").get_json()["sections"]] == ["OLD"]

    done = send(admin, schedule_xlsx_bytes(rows())).get_json()
    assert done["built"]["placed"] == 17 and done["built"]["unplaced"] == []
    data = admin.get("/api/schedule").get_json()
    assert [s["name"] for s in data["sections"]] == ["12-A", "12-B"]
    assert data["built"] and not data["published"]
    reyes = next(t for t in data["teachers"] if t["name"] == "REYES")
    assert reyes["user_id"] and reyes["blocked"] == [[3, 5], [4, 3], [4, 4], [4, 5]]
    # The strand rule: PEH of the HUMSS section is only on Thursday and Friday, and a swap can not move it out
    section = next(s["id"] for s in data["sections"] if s["name"] == "12-B")
    grid = admin.get(f"/api/schedule/sections/{section}/grid").get_json()["rows"]
    peh = [(day, period) for period, row in enumerate(grid) for day, cell in enumerate(row) if cell and cell["subject"] == "PEH"]
    assert len(peh) == 2 and peh[0][0] == peh[1][0] and peh[0][0] in (3, 4)  # 2 sessions a day: on one day
    free = next((0, period) for period in range(6) if grid[period][0] is None)
    assert admin.post("/api/schedule/swap", json={"section_id": section, "a": peh[0], "b": free}).status_code == 400


def test_the_downloaded_data_imports_to_the_same_data(admin):
    send(admin, schedule_xlsx_bytes(rows()))
    admin.post("/api/schedule/teachers", json={"name": "IDLE", "blocked": [[0, 0]]})  # no subjects, but a limit
    before = admin.get("/api/schedule").get_json()
    copy = admin.get("/schedule/data.xlsx").data
    assert send(admin, copy).get_json()["errors"] == []
    after = admin.get("/api/schedule").get_json()

    def plain(data):
        teachers = {item["id"]: item["name"] for item in data["teachers"]}
        sections = {item["id"]: item["name"] for item in data["sections"]}
        return (sorted((sections[a["section_id"]], a["subject"], teachers[a["teacher_id"]], a["per_week"], a["days"], a["days_must"], a["per_day"], a["periods"])
                       for a in data["assignments"]),
                [{**item, "id": 0} for item in data["sections"]], [{**item, "id": 0} for item in data["teachers"]])

    assert plain(before) == plain(after)
    assert [a["periods"] for a in after["assignments"] if a["subject"] == "RESEARCH"] == [[0, 1]]


def test_problems_are_listed_by_sheet_and_row_and_nothing_is_saved(admin):
    bad = rows(
        load=[{"teacher": "CRUZ", "subject": "CAPSTONE", "count": 4, "per_week": 5, "sections": "12-A, 12-B"},
              {"teacher": "CRUZ", "subject": "RESEARCH", "per_week": 5, "sections": "12-X"},
              {"teacher": "REYES", "subject": "PEH", "per_week": 13, "sections": "12-B"}],
        limits=[{"teacher": "NOBODY", "day0": "6"}, {"teacher": "CRUZ", "day0": "10:25 onwards", "username": "missing"}])
    answer = send(admin, schedule_xlsx_bytes(bad)).get_json()
    assert answer["built"] is None and answer["summary"] is None
    found = {(p["sheet"], p["row"], p["message"]) for p in answer["errors"]}
    assert {
        ("1. Teaching load", 5, "The number of sections is 4 but 2 are listed."),
        ("1. Teaching load", 6, "12-X is not in the Sections sheet."),
        ("1. Teaching load", 7, "PEH of 12-B needs 13 periods on its days, but REYES can only teach 12 then."),
        ("2. Sections", 5, "12-A takes PEH, but no teacher has it in the Teaching load sheet."),
        ("4. Teacher limits", 5, "NOBODY is not in the Teaching load sheet."),
        ("4. Teacher limits", 6, "Monday: write period numbers from 1 to 6, such as 6 or 4-6, or All."),
        ("4. Teacher limits", 6, "There is no active teacher account with the username missing."),
    } <= found
    assert admin.get("/api/schedule").get_json()["sections"] == []


def test_class_hours_in_the_file_become_the_schools(admin):
    week = Week((0, 1, 2, 3, 5), (("7:00", "8:00"), ("8:00", "9:00"), ("9:30", "10:30"), ("10:30", "11:30"), ("12:30", "13:30")))
    changed = rows(limits=[{"teacher": "REYES", "day5": "5"}], rules=[{"target": "12-B", "subject": "PEH", "days": "Sat", "mode": "Must"}])
    assert send(admin, schedule_xlsx_bytes(changed, week)).get_json()["errors"] == []
    data = admin.get("/api/schedule").get_json()
    assert data["days"][-1] == "Saturday" and [p["label"] for p in data["periods"]][-1] == "12:30 - 1:30 PM"
    assert [p["break_after"] for p in data["periods"]] == [False, True, False, True, False] and data["period_minutes"] == 60
    assert next(t["blocked"] for t in data["teachers"] if t["name"] == "REYES") == [[4, 4]]  # Saturday is the fifth school day
    assert [a["days"] for a in data["assignments"] if a["days"]] == [[4]]
    assert send(admin, admin.get("/schedule/data.xlsx").data).get_json()["errors"] == []  # and it downloads the same
    assert admin.get("/api/schedule").get_json()["week"] == data["week"]
    friday = rows(limits=[], rules=[{"target": "12-B", "subject": "PEH", "days": "Fri", "mode": "Must"}])
    assert [p["sheet"] for p in send(admin, schedule_xlsx_bytes(friday, week)).get_json()["errors"]] == ["5. Section rules"]


def test_wrong_class_hours_and_other_files_are_refused(admin):
    book = load_workbook(io.BytesIO(schedule_xlsx_bytes(rows())))
    book["3. Class hours"]["D5"] = "7:00 AM"  # after its end, 6:50
    book.create_sheet("NOTES")["A1"] = "PE only on Friday"
    output = io.BytesIO()
    book.save(output)
    answer = send(admin, output.getvalue(), dry_run=True).get_json()
    assert [(p["sheet"], p["row"]) for p in answer["errors"]] == [("3. Class hours", None)]
    assert [p["sheet"] for p in answer["warnings"]] == ["NOTES"]  # said, not skipped quietly

    del book["2. Sections"]
    output = io.BytesIO()
    book.save(output)
    assert send(admin, output.getvalue()).status_code == 400
    assert send(admin, b"not excel").status_code == 400
    # The blank form only has example rows, which are skipped
    blank = send(admin, admin.get("/schedule/form.xlsx").data).get_json()
    assert blank["errors"] and blank["built"] is None


def test_a_form_from_before_the_sessions_a_day_and_periods_columns_still_imports(admin):
    book = load_workbook(io.BytesIO(schedule_xlsx_bytes(rows())))
    page = book["1. Teaching load"]
    page.unmerge_cells("A2:I2")
    page.delete_cols(9)
    book["5. Section rules"].unmerge_cells("A2:E2")
    book["5. Section rules"].delete_rows(7)  # the rule with only periods
    book["5. Section rules"].delete_cols(5)
    output = io.BytesIO()
    book.save(output)
    assert send(admin, output.getvalue()).get_json()["errors"] == []
    assert {a["per_day"] for a in admin.get("/api/schedule").get_json()["assignments"]} == {None}
