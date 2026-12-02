"""Admin: Teachers and Students pages (the same page) and their API."""

import io

from flask import Blueprint, jsonify, render_template, request, send_file

from myguro.database import get_db
from myguro.domain.accounts import ACCOUNT_ROLES, GRADES
from myguro.errors import ValidationError, say
from myguro.exports import login_details_xlsx_bytes
from myguro.imports import read_gender_rows, read_student_rows, template_xlsx_bytes
from myguro.services import AccountService, SettingsService
from myguro.web.security import current_user, json_body, role_required_api, role_required_page

bp = Blueprint("accounts", __name__)


def service():
    return AccountService(get_db(), current_user())


@bp.get("/users")
@role_required_page("admin")
def users_page():
    """The one Users page: ?role=teacher, student (the default) or supervisor picks the list."""
    role = request.args.get("role", "student")
    return render_template("users.html", user=current_user(), role=role if role in ACCOUNT_ROLES else "student")


# The old addresses still work (bookmarks, links on the dashboard): the same page, one role each.
@bp.get("/teachers")
@role_required_page("admin")
def teachers_page():
    return render_template("users.html", user=current_user(), role="teacher")


@bp.get("/students")
@role_required_page("admin")
def students_page():
    return render_template("users.html", user=current_user(), role="student")


@bp.get("/supervisors")
@role_required_page("admin")
def supervisors_page():
    return render_template("users.html", user=current_user(), role="supervisor")


@bp.get("/api/users")
@role_required_api("admin")
def api_list():
    """?role=teacher (default) or student, ?q= search, ?grade= (empty = no grade) and ?section= and ?status= (active, pending, deactivated) and ?recovery= (yes, no) and ?gender= (male, female, none) (advanced filters), ?sort= (name, name_desc, login_new, login_old), ?page= and ?per_page= (20 by default)."""
    args = request.args
    return jsonify(service().list(
        args.get("role", "teacher"),
        query=args.get("q", ""),
        grade=args.get("grade") if "grade" in args else None,
        page=args.get("page", 1, type=int),
        per_page=args.get("per_page", 20, type=int),
        section=args.get("section", ""),
        status=args.get("status") or None,
        recovery=args.get("recovery") or None,
        gender=args.get("gender") or None,
        sort=args.get("sort", "name"),
    ))


@bp.post("/api/users")
@role_required_api("admin")
def api_create():
    user, temp_password = service().create(json_body())
    return jsonify(user=user, temp_password=temp_password), 201


@bp.put("/api/users/batch")
@role_required_api("admin")
def api_batch_update():
    """Grade, section and/or gender of many students: {user_ids or match: {q, grade, section, status, recovery,
    gender}, grade?, section?, gender?}."""
    return jsonify(updated=service().batch_update(json_body()))


@bp.post("/api/users/batch-activate")
@role_required_api("admin")
def api_batch_activate():
    """Enable students: {user_ids or match: {q, grade, section, status}}. Returns {activated, skipped}."""
    return jsonify(service().batch_activate(json_body()))


@bp.post("/api/users/batch-reset-passwords")
@role_required_api("admin")
def api_batch_reset_passwords():
    """New temporary passwords for students: {user_ids or match: {q, grade, section, status}}.
    Returns {students: [{id, name, username, grade, section, password}]}, shown once."""
    return jsonify(service().batch_reset_passwords(json_body()))


@bp.post("/api/users/login-details")
@role_required_api("admin")
def api_login_details():
    """The Excel file of login details for the posted students ({students: [{name, username, password, grade,
    section}]}), made right after an import or new passwords, while the passwords are still known."""
    students = service().clean_login_details(json_body())
    return send_file(io.BytesIO(login_details_xlsx_bytes(students)), as_attachment=True,
                     download_name="MyGuro login details.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.post("/api/users/batch-delete")
@role_required_api("admin")
def api_batch_delete():
    """Delete students never activated: {user_ids or match: {q, grade, section, status}}.
    Activated students (even deactivated now) are skipped."""
    return jsonify(service().batch_delete(json_body()))


@bp.put("/api/users/<int:user_id>")
@role_required_api("admin")
def api_update(user_id):
    user, temp_password = service().update(user_id, json_body())
    result = {"user": user}
    if temp_password:
        result["temp_password"] = temp_password
    return jsonify(result)


def enabled_grades():
    """The grades the school uses, Kinder first (the order of the Excel dropdown)."""
    disabled = SettingsService(get_db(), current_user()).disabled_grades()
    return [grade for grade in GRADES if grade not in disabled]


@bp.get("/students/import-template.xlsx")
@role_required_page("admin")
def import_template():
    """The Excel file to fill in for importing students."""
    return send_file(io.BytesIO(template_xlsx_bytes(enabled_grades())), as_attachment=True,
                     download_name="MyGuro students template.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.post("/api/users/import")
@role_required_api("admin")
def api_import_students():
    """Import students from an uploaded .xlsx (form field "file"). dry_run=1 only checks it."""
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise ValidationError("Choose an Excel file (.xlsx).")
    rows = read_student_rows(upload.read())
    result = service().import_students(rows, dry_run=request.form.get("dry_run") == "1")
    for problem in result["errors"]:  # the row problems are data, not raised errors: say them in the person's language
        problem["message"] = say(problem["message"])
    return jsonify(result)



@bp.post("/api/users/gender-import")
@role_required_api("admin")
def api_import_genders():
    """Set existing students' gender from a class list (.xlsx, form field "file"). dry_run=1 only checks it."""
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise ValidationError("Choose an Excel file (.xlsx).")
    result = service().import_genders(read_gender_rows(upload.read()), dry_run=request.form.get("dry_run") == "1")
    for problem in result["errors"]:  # data, not raised errors: say them in the person's language
        problem["message"] = say(problem["message"])
    return jsonify(result)
