"""Recovery codes: make one (logged in), and choose a new password with one (forgot the password)."""

from flask import Blueprint, current_app, jsonify, redirect, render_template, url_for

from myguro.database import get_db
from myguro.services import LoginThrottle, RecoveryService
from myguro.web.security import client_address, client_device, current_user, json_body, login_required_api, login_required_page

bp = Blueprint("recovery", __name__)


@bp.get("/forgot-password")
def forgot_page():
    if current_user():
        return redirect(url_for("dashboard.page"))
    return render_template("forgot_password.html")


@bp.get("/login-help")
def login_help_page():
    """Trouble logging in: forgot the username or password, locked out, no account. No login needed."""
    if current_user():
        return redirect(url_for("dashboard.page"))
    return render_template("login_help.html", max_tries=LoginThrottle.MAX_ATTEMPTS,
                           lock_minutes=LoginThrottle.LOCK_SECONDS // 60)


@bp.get("/recovery-code")
@login_required_page
def code_page():
    return render_template("recovery_code.html", user=current_user())


@bp.get("/api/recovery-code")
@login_required_api
def api_status():
    return jsonify(RecoveryService(get_db(), current_user()).status())


@bp.post("/api/recovery-code")
@login_required_api
def api_create():
    """{current_password, replace} -> {code}: shown once. If there is a code already, replace must be true."""
    data = json_body()
    return jsonify(RecoveryService(get_db(), current_user()).create(data.get("current_password"),
                                                                    data.get("replace"))), 201


@bp.post("/api/recover")
def api_recover():
    """{username, code, new_password} -> {ok, uses_left}. Each use takes one of the code's uses. No login needed (the person forgot the password)."""
    data = json_body()
    return jsonify(RecoveryService(get_db()).recover(
        data.get("username"), data.get("code"), data.get("new_password"), client_address(),
        current_app.extensions["login_throttle"], client_device()))
