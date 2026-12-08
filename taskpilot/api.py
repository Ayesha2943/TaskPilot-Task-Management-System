"""JSON REST API under /api."""
from flask import Blueprint, jsonify, request, session

from . import models

bp = Blueprint("api", __name__, url_prefix="/api")


def error(message, status):
    return jsonify(error=message), status


@bp.before_request
def guard():
    if request.method in ("POST", "PATCH") and not isinstance(
            request.get_json(silent=True), dict):
        return error("Send a JSON object.", 400)
    if request.endpoint not in ("api.register", "api.login") and "user_id" not in session:
        return error("Log in first.", 401)


@bp.errorhandler(models.ValidationError)
def invalid(exc):
    return error(str(exc), 400)


@bp.post("/register")
def register():
    data = request.get_json()
    user_id = models.create_user(data.get("username"), data.get("password"))
    session.clear()
    session["user_id"] = user_id
    return jsonify(id=user_id), 201


@bp.post("/login")
def login():
    data = request.get_json()
    user_id = models.authenticate(data.get("username"), data.get("password"))
    if not user_id:
        return error("Wrong username or password.", 401)
    session.clear()
    session["user_id"] = user_id
    return jsonify(id=user_id)


@bp.get("/tasks")
def index():
    filters = {key: request.args.get(key, "") for key in ("search", "priority", "status")}
    return jsonify([t.to_dict() for t in models.list_tasks(session["user_id"], **filters)])


@bp.post("/tasks")
def create():
    data = request.get_json()
    task = models.add_task(session["user_id"], data.get("title"),
                           data.get("priority", "Medium"), data.get("deadline"))
    return jsonify(task.to_dict()), 201


@bp.patch("/tasks/<int:task_id>")
def update(task_id):
    allowed = {"title", "priority", "deadline", "done"}
    changes = {k: v for k, v in request.get_json().items() if k in allowed}
    task = models.update_task(session["user_id"], task_id, **changes)
    return jsonify(task.to_dict()) if task else error("Task not found.", 404)


@bp.delete("/tasks/<int:task_id>")
def delete(task_id):
    if models.delete_task(session["user_id"], task_id):
        return "", 204
    return error("Task not found.", 404)


@bp.get("/stats")
def statistics():
    return jsonify(models.stats(session["user_id"]))
