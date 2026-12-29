"""The schedule generator: the admin's setup and timetable pages, and each teacher's own schedule."""

import io

from flask import Blueprint, jsonify, render_template, request, send_file

from myguro.database import get_db
from myguro.errors import ValidationError, say
from myguro.schedule_excel import (WORD_SHEETS, read_schedule_file, schedule_xlsx_bytes, titles,
                                   word_details_xlsx_bytes)
from myguro.services import ScheduleService, ScheduleWordService
from myguro.web.security import current_user, json_body, role_required_api, role_required_page

bp = Blueprint("schedule", __name__)


def service():
    return ScheduleService(get_db(), current_user())


def word_service():
    return ScheduleWordService(get_db(), current_user())


@bp.get("/schedule")
@role_required_page("admin")
def admin_page():
    return render_template("schedule.html", user=current_user())


@bp.get("/my-schedule")
@role_required_page("teacher")
def my_page():
    return render_template("my_schedule.html", user=current_user())


def excel_answer(content, name):
    return send_file(io.BytesIO(content), as_attachment=True, download_name=name,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.get("/schedule/form.xlsx")
@role_required_page("admin")
def blank_form():
    """The Excel form to fill in, with example rows."""
    return excel_answer(schedule_xlsx_bytes(week=service().week), "MyGuro schedule form.xlsx")


@bp.get("/schedule/data.xlsx")
@role_required_page("admin")
def current_data():
    """The current sections, teachers and subjects in the same form, to edit and import again."""
    return excel_answer(schedule_xlsx_bytes(service().export_rows(), service().week), "MyGuro schedule data.xlsx")


@bp.post("/api/schedule/import")
@role_required_api("admin")
def api_import():
    """Replace the schedule data with an uploaded .xlsx (form field "file") and build. dry_run=1 only checks it."""
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise ValidationError("Choose an Excel file (.xlsx).")
    rows, ignored = read_schedule_file(upload.read())
    result = service().import_file(rows, titles(), dry_run=request.form.get("dry_run") == "1")
    result["warnings"] += [{"sheet": sheet, "row": None, "message": "This sheet is not read. Use Teacher limits or Section rules."}
                           for sheet in ignored]
    for problem in result["errors"] + result["warnings"]:  # data, not raised errors: say them in the person's language
        problem["message"] = say(problem["message"])
    return jsonify(result)


# --- the Word files ---

def word_answer(content, name):
    return send_file(io.BytesIO(content), as_attachment=True, download_name=name,
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


@bp.get("/schedule/teachers.docx")
@role_required_page("admin")
def teachers_word():
    """The teachers' program: a page per teacher, or only ?id=."""
    return word_answer(word_service().teachers_docx(request.args.get("id", type=int)), "Teachers program.docx")


@bp.get("/schedule/sections.docx")
@role_required_page("admin")
def sections_word():
    """The class program: a page per section, or only ?id=."""
    return word_answer(word_service().sections_docx(request.args.get("id", type=int)), "Class program.docx")


@bp.get("/schedule/word-details.xlsx")
@role_required_page("admin")
def word_details_form():
    """The details the Word files need (Excel), with the teachers and subjects of the schedule and what is saved."""
    return excel_answer(word_details_xlsx_bytes(word_service().details_rows()), "MyGuro Word details.xlsx")


@bp.get("/api/schedule/word")
@role_required_api("admin")
def api_word_status():
    return jsonify(word_service().status())


@bp.post("/api/schedule/word/details")
@role_required_api("admin")
def api_word_details():
    """Save the details from an uploaded .xlsx (form field "file")."""
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise ValidationError("Choose an Excel file (.xlsx).")
    rows, _ = read_schedule_file(upload.read(), WORD_SHEETS)
    result = word_service().save_details(rows, titles(WORD_SHEETS))
    for problem in result["errors"]:
        problem["message"] = say(problem["message"])
    return jsonify(result)


@bp.post("/api/schedule/word/letterhead")
@role_required_api("admin")
def api_word_letterhead():
    """Save the header and footer of an uploaded .docx (form field "file") for the Word files."""
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise ValidationError("Choose a Word file (.docx).")
    word_service().save_letterhead(upload.read())
    return jsonify(ok=True)


@bp.get("/api/schedule")
@role_required_api("admin")
def api_overview():
    return jsonify(service().overview())


@bp.put("/api/schedule/rules")
@role_required_api("admin")
def api_rules():
    return jsonify(rules=service().set_rules(json_body()))


@bp.put("/api/schedule/week")
@role_required_api("admin")
def api_week():
    """{days, periods, sure}: change the school days and the class hours (see ScheduleService.set_week)."""
    return jsonify(service().set_week(json_body()))


@bp.post("/api/schedule/sections")
@role_required_api("admin")
def api_add_section():
    return jsonify(id=service().add_section(json_body())), 201


@bp.put("/api/schedule/sections/<int:section_id>")
@role_required_api("admin")
def api_update_section(section_id):
    service().update_section(section_id, json_body())
    return jsonify(ok=True)


@bp.delete("/api/schedule/sections/<int:section_id>")
@role_required_api("admin")
def api_delete_section(section_id):
    service().delete_section(section_id)
    return jsonify(ok=True)


@bp.post("/api/schedule/teachers")
@role_required_api("admin")
def api_add_teacher():
    return jsonify(id=service().add_teacher(json_body())), 201


@bp.put("/api/schedule/teachers/<int:teacher_id>")
@role_required_api("admin")
def api_update_teacher(teacher_id):
    service().update_teacher(teacher_id, json_body())
    return jsonify(ok=True)


@bp.delete("/api/schedule/teachers/<int:teacher_id>")
@role_required_api("admin")
def api_delete_teacher(teacher_id):
    service().delete_teacher(teacher_id)
    return jsonify(ok=True)


@bp.put("/api/schedule/assignments")
@role_required_api("admin")
def api_set_assignment():
    """{section_id, subject, teacher_id, per_week}: add the subject to the section or change it."""
    return jsonify(id=service().set_assignment(json_body()))


@bp.delete("/api/schedule/assignments/<int:assignment_id>")
@role_required_api("admin")
def api_delete_assignment(assignment_id):
    service().delete_assignment(assignment_id)
    return jsonify(ok=True)


@bp.post("/api/schedule/generate")
@role_required_api("admin")
def api_generate():
    return jsonify(service().generate(json_body()))


@bp.post("/api/schedule/swap")
@role_required_api("admin")
def api_swap():
    return jsonify(service().swap(json_body()))


@bp.post("/api/schedule/place")
@role_required_api("admin")
def api_place():
    """{section_id, subject, day, period}: put a period that was not placed in a free one."""
    return jsonify(service().place(json_body()))


@bp.post("/api/schedule/trade")
@role_required_api("admin")
def api_trade():
    """{moves, views, save}: try moves between two timetables, or save them (see ScheduleService.trade)."""
    return jsonify(service().trade(json_body()))


@bp.put("/api/schedule/published")
@role_required_api("admin")
def api_published():
    return jsonify(published=service().set_published(json_body()))


@bp.get("/api/schedule/grids/<by>")
@role_required_api("admin")
def api_all_grids(by):
    """Every timetable at once: by is "sections" or "teachers"."""
    return jsonify(grids=service().all_grids(by))


@bp.get("/api/schedule/sections/<int:section_id>/grid")
@role_required_api("admin")
def api_section_grid(section_id):
    return jsonify(service().section_grid(section_id))


@bp.get("/api/schedule/teachers/<int:teacher_id>/grid")
@role_required_api("admin")
def api_teacher_grid(teacher_id):
    return jsonify(service().teacher_grid(teacher_id))


@bp.get("/api/my-schedule")
@role_required_api("teacher")
def api_my_schedule():
    return jsonify(service().my_schedule())
