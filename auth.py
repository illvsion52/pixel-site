from functools import wraps

from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, session, g)

import database as db
from navigation import pixel_redirect_target

auth_bp = Blueprint("auth", __name__)


def current_user():
    if "current_user" not in g:
        uid = session.get("user_id")
        g.current_user = db.pixel_user(uid) if uid else None
    return g.current_user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Войдите в аккаунт, чтобы продолжить.", "error")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user().role != "admin":
            flash("Этот раздел доступен только администратору.", "error")
            return redirect(url_for("auth.account"))
        return view(*args, **kwargs)
    return wrapped


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("main.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        password2 = request.form.get("password2", "")

        errors = []
        if len(username) < 2:
            errors.append("Имя должно быть не короче 2 символов.")
        if "@" not in email or "." not in email:
            errors.append("Укажите корректный e-mail.")
        if len(password) < 6:
            errors.append("Пароль должен быть не короче 6 символов.")
        if password != password2:
            errors.append("Пароли не совпадают.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("register.html",
                                   username=username, email=email)

        user, err = db.pixel_user_add(username, email, password, role="client")
        if err:
            flash(err, "error")
            return render_template("register.html",
                                   username=username, email=email)

        session.pop("csrf_token", None)
        session["user_id"] = user.id
        flash("Регистрация прошла успешно. Добро пожаловать!", "success")
        return redirect(url_for("main.index"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("main.index"))
    nxt = pixel_redirect_target(request.form.get("next") if request.method == "POST" else request.args.get("next"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.pixel_user_verify(email, password)
        if not user:
            flash("Неверный e-mail или пароль.", "error")
            return render_template("login.html", email=email, next_target=nxt)

        session.pop("csrf_token", None)
        session["user_id"] = user.id
        flash("Вы вошли в аккаунт.", "success")
        if nxt:
            return redirect(nxt)
        if user.role == "admin":
            return redirect(url_for("auth.admin"))
        return redirect(url_for("main.index"))

    return render_template("login.html", next_target=nxt)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    session.pop("csrf_token", None)
    flash("Вы вышли из аккаунта.", "success")
    return redirect(url_for("main.index"))


@auth_bp.route("/account")
@login_required
def account():
    user = current_user()
    messages = db.pixel_request_by_user(user.id) if user.role != "admin" else []
    return render_template("account.html", user=user, messages=messages)


@auth_bp.route("/admin")
@admin_required
def admin():
    return render_template("admin.html",
                           messages=db.pixel_request_all(),
                           unread=db.pixel_request_unread())


@auth_bp.route("/admin/message/<int:mid>/reply", methods=["POST"])
@admin_required
def admin_reply(mid):
    reply = request.form.get("reply", "").strip()
    if not reply or len(reply) > 4000:
        flash("Введите ответ длиной от 1 до 4000 символов.", "error")
    elif db.pixel_request_reply(mid, reply):
        flash("Ответ сохранён и доступен клиенту в личном кабинете.", "success")
    else:
        flash("Заявка не найдена или отправлена без аккаунта.", "error")
    return redirect(url_for("auth.admin"))


@auth_bp.route("/admin/message/<int:mid>/read", methods=["POST"])
@admin_required
def admin_mark_read(mid):
    db.pixel_request_mark_read(mid)
    return redirect(url_for("auth.admin"))


@auth_bp.route("/admin/message/<int:mid>/delete", methods=["POST"])
@admin_required
def admin_delete(mid):
    db.pixel_request_delete(mid)
    flash("Заявка удалена.", "success")
    return redirect(url_for("auth.admin"))
