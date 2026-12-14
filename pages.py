from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, session, Response)

import database as db
from auth import current_user
from navigation import pixel_redirect_target

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/about")
def about():
    return render_template("about.html")


@main_bp.route("/contacts", methods=["GET", "POST"])
def contacts():
    user = current_user()
    if request.method == "POST":
        if user and user.role == "admin":
            flash("Администратор обрабатывает заявки, а не отправляет их.", "error")
            return redirect(url_for("auth.admin"))
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        body = request.form.get("body", "").strip()
        if not name or not email or not body:
            flash("Пожалуйста, заполните имя, e-mail и сообщение.", "error")
        else:
            db.pixel_request_add(name, email, subject, body, user_id=user.id if user else None)
            flash("Спасибо! Ваше сообщение отправлено, мы свяжемся с вами.", "success")
            return redirect(url_for("main.contacts"))
    return render_template("contacts.html")


@main_bp.route("/sitemap")
@main_bp.route("/sitemap.xml", endpoint="sitemap_xml")
def sitemap():
    content = {
        "services": db.pixel_services(),
        "cases": db.pixel_cases(),
        "articles": db.pixel_articles(),
    }
    if request.endpoint == "main.sitemap_xml":
        return Response(render_template("sitemap.xml", **content),
                        mimetype="application/xml")
    return render_template("sitemap.html", **content)


@main_bp.route("/robots.txt")
def robots():
    rules = [
        "User-agent: *",
        "Disallow: /theme/",
        "Disallow: /logout",
        "Disallow: /admin/",
        f"Sitemap: {url_for('main.sitemap_xml', _external=True)}",
    ]
    return Response("\n".join(rules) + "\n", mimetype="text/plain")


@main_bp.route("/search")
def search():
    q = request.args.get("q", "").strip()
    results = {"services": [], "cases": [], "articles": [], "news": []}
    if q:
        results = db.pixel_search(q)
    total = sum(len(v) for v in results.values())
    return render_template("search.html", q=q, results=results, total=total)


@main_bp.route("/theme/<mode>")
def set_theme(mode):
    if mode in ("standard", "accessible"):
        session["theme"] = mode
    return redirect(pixel_redirect_target(request.referrer, allow_same_origin=True) or url_for("main.index"))
