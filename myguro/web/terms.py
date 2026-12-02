"""Terms of a school year: everyone reads them (term filters), the admin adds, changes and removes them."""

from flask import Blueprint, jsonify

from myguro.database import get_db
from myguro.services import TermService
from myguro.web.security import current_user, json_body, role_required_api

bp = Blueprint("terms", __name__)


def service():
    return TermService(get_db(), current_user())


@bp.get("/api/terms")
@role_required_api("admin", "teacher", "student")
def api_list():
    """The terms of the year being looked at: {year_id, terms: [{id, name, start_day, end_day}], current_id,
    default_id}."""
    return jsonify(service().overview())


@bp.post("/api/terms")
@role_required_api("admin")
def api_add():
    return jsonify(service().add(json_body())), 201


@bp.put("/api/terms/<int:term_id>")
@role_required_api("admin")
def api_update(term_id):
    return jsonify(service().update(term_id, json_body()))


@bp.delete("/api/terms/<int:term_id>")
@role_required_api("admin")
def api_delete(term_id):
    return jsonify(service().delete(term_id))
