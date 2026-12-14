from datetime import datetime
from secrets import compare_digest, token_urlsafe
import os

from flask import Flask, render_template, session, request, abort

from config import Config
import database as db


def pixel_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = token_urlsafe(32)
    return session["csrf_token"]


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    from pages import main_bp
    from content import content_bp
    from auth import auth_bp, current_user
    app.register_blueprint(main_bp)
    app.register_blueprint(content_bp)
    app.register_blueprint(auth_bp)

    db.pixel_init_db()
    db.pixel_seed()

    app.jinja_env.globals["pixel_csrf_token"] = pixel_csrf_token

    @app.before_request
    def pixel_check_csrf():
        if request.method == "POST":
            token = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not token.isascii() or not compare_digest(token, expected):
                abort(400, description="Обновите страницу и повторите отправку формы.")

    @app.context_processor
    def inject_globals():
        user = current_user()
        return {
            "site_name": app.config["SITE_NAME"],
            "current_year": datetime.utcnow().year,
            "theme": session.get("theme", "standard"),
            "current_user": user,
            "unread_count": db.pixel_request_unread() if user and user.role == "admin" else 0,
        }

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("404.html"), 404

    return app


if __name__ == "__main__":
    app = create_app()
    if os.environ.get("PIXEL_PUBLIC") != "1":
        print("Demo accounts for a new database (existing passwords are unchanged):")
        print("admin@pixel-studio.ru:", Config.PIXEL_ADMIN_PASSWORD)
        print("client@example.ru:", Config.PIXEL_CLIENT_PASSWORD)
    app.run(debug=False, use_reloader=False)
