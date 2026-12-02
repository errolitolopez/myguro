"""Admin: setting existing students' gender from a class list in Excel."""

import io

from openpyxl import Workbook

from conftest import error


def class_list(rows, header=("No.", "Student", None), title=None):
    """An .xlsx class list (bytes): an optional title row, the header (the gender column may have no name), rows."""
    workbook = Workbook()
    sheet = workbook.active
    if title:
        sheet.append([title])
    sheet.append(list(header))
    for row in rows:
        sheet.append(list(row))
    data = io.BytesIO()
    workbook.save(data)
    return data.getvalue()


def upload(admin, content, dry_run):
    return admin.post("/api/users/gender-import", data={"file": (io.BytesIO(content), "list.xlsx"),
                                                        "dry_run": "1" if dry_run else "0"},
                      content_type="multipart/form-data")


def gender_of(admin, username):
    return admin.get("/api/users", query_string={"role": "student", "q": username}).get_json()["users"][0]["gender"]


def test_preview_then_update_a_gradebook_class_list(admin):
    # Like a teacher's gradebook export: a title row, "Student" names, and a gender column without a name
    admin.post("/api/users", json={"role": "student", "last_name": "Domingo", "first_name": "Jose", "middle_initial": "C",
                                   "username": "jdomingo99", "gender": "male"})  # now two "Domingo, Jose C."
    content = class_list([
        (1, "DELA CRUZ, Juan A", "FEMALE"),        # other capitals, no dot
        (2, "Flores, Maria B.", "Female"),         # already female: unchanged
        (3, "Domingo, Jose C.", "MALE"),           # two students have this name: skipped
        (4, "Nobody, Here", "Male"),               # no account: skipped
        (None, None, None),                        # an empty row
    ], title="Grade 9 - Rizal")
    preview = upload(admin, content, True).get_json()
    assert preview["errors"] == [] and preview["updated"] is False and preview["unchanged"] == 1
    assert [(c["row"], c["name"], c["was"], c["gender"]) for c in preview["changes"]] == [
        (3, "Dela Cruz, Juan A.", "male", "female")]
    assert preview["not_found"] == [{"row": 6, "name": "Nobody, Here"}]
    assert preview["same_name"] == [{"row": 5, "name": "Domingo, Jose C."}]
    assert gender_of(admin, "jdelacruz01") == "male"  # a check changes nothing

    done = upload(admin, content, False).get_json()
    assert done["updated"] is True and len(done["changes"]) == 1
    assert gender_of(admin, "jdelacruz01") == "female"
    log = admin.get("/api/log", query_string={"q": "class list"}).get_json()["entries"]
    assert log[0]["summary"] == "Set the gender of 1 student from a class list."
    again = upload(admin, content, False).get_json()
    assert again["updated"] is False and again["changes"] == [] and again["unchanged"] == 2


def test_last_and_first_name_columns_without_middle_initial(admin):
    content = class_list([("Torres", "Ana", "M"), ("Castillo", "Mark", "F")],
                         header=("Last name", "First name", "Sex"))
    data = upload(admin, content, False).get_json()
    assert [(c["name"], c["gender"]) for c in data["changes"]] == [("Torres, Ana D.", "male"),
                                                                  ("Castillo, Mark", "female")]
    assert gender_of(admin, "atorres04") == "male"


def test_problems_change_nothing(admin):
    content = class_list([
        (1, "Dela Cruz, Juan A.", "Female"),
        (2, "Flores, Maria B.", "girl"),
        (3, None, "Male"),
        (4, "Dela Cruz, Juan", "Male"),   # the same student as row 3 (found by last + first name)
    ], header=("No.", "Name", "Gender"))
    data = upload(admin, content, False).get_json()
    assert [(e["row"], e["message"]) for e in data["errors"]] == [
        (3, "Gender must be Male or Female."), (4, "The name is missing."), (5, "The same student as row 2.")]
    assert data["updated"] is False and gender_of(admin, "jdelacruz01") == "male"


def test_bad_files_and_only_admin(admin, teacher):
    needs = 'The file needs a column of names ("Name", "Student", or "Last name" and "First name") and a Gender column.'
    assert error(upload(admin, class_list([("Reyes, Ana", "Grade 9")], header=("Name", "Grade")), True)) == needs
    assert error(upload(admin, class_list([("Male",)], header=("Gender",)), True)) == needs
    assert error(upload(admin, b"not excel", True)).startswith("This is not an Excel .xlsx file")
    assert teacher.post("/api/users/gender-import", data={}, content_type="multipart/form-data").status_code == 403
