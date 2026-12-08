"""HTML pages."""
from functools import wraps

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)

from . import models

bp = Blueprint("web", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("web.login"))
        return view(*args, **kwargs)
    return wrapped


def start_session(user_id):
    session.clear()
    session["user_id"] = user_id


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            start_session(models.create_user(
                request.form.get("username", ""), request.form.get("password", "")))
            return redirect(url_for("web.dashboard"))
        except models.ValidationError as error:
            flash(str(error))
    return render_template("auth.html", mode="Register")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user_id = models.authenticate(
            request.form.get("username", ""), request.form.get("password", ""))
        if user_id:
            start_session(user_id)
            return redirect(url_for("web.dashboard"))
        flash("Wrong username or password.")
    return render_template("auth.html", mode="Log in")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("web.login"))


@bp.get("/")
@login_required
def dashboard():
    filters = {key: request.args.get(key, "") for key in ("search", "priority", "status")}
    return render_template(
        "dashboard.html",
        tasks=models.list_tasks(session["user_id"], **filters),
        stats=models.stats(session["user_id"]),
        filters=filters,
    )


@bp.post("/tasks")
@login_required
def add():
    try:
        models.add_task(session["user_id"], request.form.get("title", ""),
                        request.form.get("priority", ""), request.form.get("deadline"))
    except models.ValidationError as error:
        flash(str(error))
    return redirect(url_for("web.dashboard"))


@bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit(task_id):
    task = models.get_task(session["user_id"], task_id) or abort(404)
    if request.method == "POST":
        try:
            models.update_task(
                session["user_id"], task_id,
                title=request.form.get("title", ""),
                priority=request.form.get("priority", ""),
                deadline=request.form.get("deadline") or None)
            return redirect(url_for("web.dashboard"))
        except models.ValidationError as error:
            flash(str(error))
    return render_template("edit.html", task=task)


@bp.post("/tasks/<int:task_id>/toggle")
@login_required
def toggle(task_id):
    task = models.get_task(session["user_id"], task_id) or abort(404)
    models.update_task(session["user_id"], task_id, done=not task.done)
    return redirect(url_for("web.dashboard"))


@bp.post("/tasks/<int:task_id>/delete")
@login_required
def delete(task_id):
    if not models.delete_task(session["user_id"], task_id):
        abort(404)
    return redirect(url_for("web.dashboard"))
