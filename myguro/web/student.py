"""Students: My activities, My record and answering."""

from flask import Blueprint, jsonify, redirect, render_template, request, url_for

from myguro.config import school_today
from myguro.database import get_db
from myguro.services import StudentWorkService
from myguro.web.security import current_user, json_body, role_required_api, role_required_page

bp = Blueprint("student", __name__)


def service():
    return StudentWorkService(get_db(), current_user())


@bp.get("/my-activities")
@role_required_page("student")
def activities_page():
    return render_template("my_activities.html", user=current_user())


@bp.get("/my-record")
@role_required_page("student")
def record_page():
    return render_template("my_record.html", user=current_user())


@bp.get("/my-activities/<int:assignment_id>")
@role_required_page("student")
def answer_page(assignment_id):
    if not service().exists(assignment_id):
        return redirect(url_for("student.activities_page"))
    if service().is_game_to_play(assignment_id):  # a game is played on its own page (a finished one is read here)
        return redirect(url_for("games.play_page", assignment_id=assignment_id))
    return render_template("answer.html", user=current_user(), assignment_id=assignment_id)


@bp.get("/api/my-activities")
@role_required_api("student")
def api_list():
    return jsonify(activities=service().list(), today=school_today().isoformat())


@bp.get("/api/my-record")
@role_required_api("student")
def api_record():
    """?term= all (the default), none, or a term id: only the activities given in that term."""
    return jsonify(record=service().record(request.args.get("term", "all")))


@bp.get("/api/my-activities/<int:assignment_id>")
@role_required_api("student")
def api_detail(assignment_id):
    return jsonify(activity=service().detail(assignment_id))


@bp.put("/api/my-activities/<int:assignment_id>/answers")
@role_required_api("student")
def api_save_answers(assignment_id):
    service().save(assignment_id, json_body().get("answers", {}))
    return jsonify(ok=True)


@bp.post("/api/my-activities/<int:assignment_id>/sections/<int:section_id>/done")
@role_required_api("student")
def api_part_done(assignment_id, section_id):
    """Mark one part as done, with its last answers ({answers}); returns the sheet like GET."""
    return jsonify(activity=service().mark_part_done(assignment_id, section_id, json_body().get("answers", {})))


@bp.post("/api/my-activities/<int:assignment_id>/submit")
@role_required_api("student")
def api_submit(assignment_id):
    return jsonify(activity=service().submit(assignment_id, json_body().get("answers", {})))


@bp.post("/api/my-activities/<int:assignment_id>/retry")
@role_required_api("student")
def api_retry(assignment_id):
    return jsonify(activity=service().retry(assignment_id))
