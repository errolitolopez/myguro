"""The schedule's Word files: placeholders for what is missing, the uploaded details and letterhead, and who can get them."""

import io

from docx import Document
from openpyxl import load_workbook

from test_schedule_import import rows, send
from myguro.schedule_excel import schedule_xlsx_bytes


def upload(client, part, content, name):
    return client.post(f"/api/schedule/word/{part}", content_type="multipart/form-data", data={"file": (io.BytesIO(content), name)})


def text_of(content):
    """Every word of a Word file's body, tables and the tables inside them too."""
    return " ".join(node.text or "" for node in Document(io.BytesIO(content)).element.body.iter() if node.tag.endswith("}t"))


def test_only_the_admin_gets_the_word_files_and_only_when_built(admin, teacher):
    for path in ("teachers.docx", "sections.docx", "word-details.xlsx"):
        assert teacher.get(f"/schedule/{path}").status_code == 302
    assert teacher.get("/api/schedule/word").status_code == 403
    assert admin.get("/schedule/teachers.docx").status_code == 400


def test_a_page_per_teacher_and_section_with_placeholders(admin):
    send(admin, schedule_xlsx_bytes(rows()))
    teachers = text_of(admin.get("/schedule/teachers.docx").data)
    assert teachers.count("TEACHERS PROGRAM") == 2 and "[Position]" in teachers and "[Term]" in teachers
    assert "12-A 101" in teachers and " 400 " in teachers  # 2 sections x 4 sessions x 50 minutes
    sections = text_of(admin.get("/schedule/sections.docx").data)
    assert sections.count("CLASS PROGRAM") == 2 and "Cruz, Ana" in sections
    one = admin.get("/api/schedule").get_json()["teachers"][0]["id"]
    assert text_of(admin.get(f"/schedule/teachers.docx?id={one}").data).count("TEACHERS PROGRAM") == 1
    assert admin.get("/schedule/teachers.docx?id=9999").status_code == 404


def test_details_fill_the_placeholders_and_survive_a_new_import(admin):
    send(admin, schedule_xlsx_bytes(rows()))
    book = load_workbook(io.BytesIO(admin.get("/schedule/word-details.xlsx").data))
    people = book["1. Teachers"]
    assert people["A5"].value == "CRUZ"
    people["B5"], people["C5"], people["I5"], people["J5"] = "ANA B. CRUZ", "Teacher II", "6-12:15, 7-1", "Grade Leader; Preparation: 600"
    book["2. Heading and signatories"]["B5"] = "Term 3"

    def content():
        output = io.BytesIO()
        book.save(output)
        return output.getvalue()

    wrong = upload(admin, "details", content(), "d.xlsx").get_json()["errors"]
    assert [(p["sheet"], p["row"]) for p in wrong] == [("1. Teachers", 5)]  # two times are neither one nor five
    people["I5"] = "6-12:15"
    assert upload(admin, "details", content(), "d.xlsx").get_json()["errors"] == []
    assert admin.get("/api/schedule/word").get_json() == {"teachers": 2, "with_details": 1, "letterhead": False}

    send(admin, schedule_xlsx_bytes(rows()))
    words = text_of(admin.get("/schedule/teachers.docx").data)
    assert "ANA B. CRUZ" in words and "Term 3" in words and "[Term]" not in words
    assert "1250" in words  # 13 periods of 50 minutes and 600 of preparation


def test_the_letterhead_keeps_the_header_but_not_the_text(admin):
    send(admin, schedule_xlsx_bytes(rows()))
    source = Document()
    source.sections[0].header.paragraphs[0].text = "Sample School"
    source.add_paragraph("PRIVATE 1234567")
    output = io.BytesIO()
    source.save(output)
    assert upload(admin, "letterhead", output.getvalue(), "l.docx").status_code == 200
    made = admin.get("/schedule/teachers.docx").data
    assert Document(io.BytesIO(made)).sections[0].header.paragraphs[0].text == "Sample School"
    assert "PRIVATE" not in text_of(made)
    empty = io.BytesIO()
    Document().save(empty)
    assert upload(admin, "letterhead", empty.getvalue(), "l.docx").status_code == 400  # no header to use
    assert upload(admin, "letterhead", b"not word", "l.docx").status_code == 400


def test_the_word_files_follow_the_schools_days_and_hours(admin):
    send(admin, schedule_xlsx_bytes(rows()))
    times = [{"start": start, "end": end, "was": was} for was, (start, end) in
             enumerate(admin.get("/api/schedule").get_json()["week"]["times"])]
    times.append({"start": "13:00", "end": "14:00", "was": None})
    assert admin.put("/api/schedule/week", json={"days": [0, 1, 2, 3, 4, 5], "periods": times}).get_json()["saved"]
    words = text_of(admin.get("/schedule/teachers.docx").data)
    assert "SATURDAY" in words and "SAT" in words and "1:00 - 2:00pm" in words and "11:15 - 1:00pm" in words
    assert "SATURDAY" in text_of(admin.get("/schedule/sections.docx").data)
