"""TaskPilot: a small task manager that ranks what to do next."""
import os
import secrets

from flask import Flask, abort, request, session

from . import db


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.path.join(app.instance_path, "taskpilot.db"),
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(config or {})

    db.init_app(app)

    from . import api, web
    app.register_blueprint(web.bp)
    app.register_blueprint(api.bp)

    def csrf_token():
        return session.setdefault("csrf", secrets.token_hex(16))

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        # The API only accepts JSON, which other sites cannot send with our cookie.
        if request.method != "POST" or request.path.startswith("/api/"):
            return
        if app.config.get("TESTING"):
            return
        expected = session.get("csrf")
        if not expected or request.form.get("csrf") != expected:
            abort(400, "Invalid form token. Reload the page and try again.")

    return app
