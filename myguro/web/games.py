"""Game mode: the student's game page and the teacher's leaderboard."""

from flask import Blueprint, jsonify, redirect, render_template, url_for

from myguro.database import get_db
from myguro.services import GameService
from myguro.web.security import current_user, json_body, role_required_api, role_required_page

bp = Blueprint("games", __name__)


def service():
    return GameService(get_db(), current_user())


@bp.get("/play/<int:assignment_id>")
@role_required_page("student")
def play_page(assignment_id):
    if not service().exists(assignment_id):
        return redirect(url_for("student.activities_page"))
    return render_template("play.html", user=current_user(), assignment_id=assignment_id)


@bp.get("/api/play/<int:assignment_id>")
@role_required_api("student")
def api_state(assignment_id):
    return jsonify(game=service().state(assignment_id))


@bp.post("/api/play/<int:assignment_id>/next")
@role_required_api("student")
def api_next(assignment_id):
    """Show the next question (its timer starts now)."""
    return jsonify(game=service().next(assignment_id))


@bp.post("/api/play/<int:assignment_id>/answer")
@role_required_api("student")
def api_answer(assignment_id):
    """{question_id, answer}: answer null when the time ran out."""
    return jsonify(game=service().answer(assignment_id, json_body()))


@bp.get("/results/<int:assignment_id>/leaderboard")
@role_required_page("teacher")
def leaderboard_page(assignment_id):
    if not service().teacher_game_exists(assignment_id):
        return redirect(url_for("activities.list_page"))
    return render_template("leaderboard.html", user=current_user(), assignment_id=assignment_id)


@bp.get("/api/assignments/<int:assignment_id>/leaderboard")
@role_required_api("teacher")
def api_leaderboard(assignment_id):
    return jsonify(leaderboard=service().leaderboard(assignment_id))
