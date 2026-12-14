from flask import Blueprint, render_template, abort, request

import database as db

content_bp = Blueprint("content", __name__)


@content_bp.route("/services")
def services():
    return render_template("services_list.html", services=db.pixel_services())


@content_bp.route("/services/<slug>")
def service_detail(slug):
    item = db.pixel_service(slug)
    if not item:
        abort(404)
    cases = db.pixel_service_cases(slug, limit=3)
    return render_template("service_detail.html", service=item, cases=cases)


@content_bp.route("/cases")
def cases():
    return render_template("cases_list.html", cases=db.pixel_cases())


@content_bp.route("/cases/<slug>")
def case_detail(slug):
    item = db.pixel_case(slug)
    if not item:
        abort(404)
    return render_template("case_detail.html", case=item)


@content_bp.route("/blog")
def blog():
    category = request.args.get("category")
    items = db.pixel_articles(category)
    categories = db.pixel_article_categories()
    return render_template("blog_list.html", articles=items,
                           categories=categories, active=category)


@content_bp.app_template_filter("read_mins")
def pixel_read_mins(body):
    words = sum(word not in ("##", "-", ">") for word in body.split())
    return max(1, (words + 149) // 150)


def pixel_page_parts(body):
    blocks, para, items = [], [], []

    def flush_para():
        if para:
            blocks.append({"type": "p", "text": " ".join(para)})
            para.clear()

    def flush_list():
        if items:
            blocks.append({"type": "ul", "points": list(items)})
            items.clear()

    for raw in body.split("\n"):
        line = raw.strip()
        if not line:
            flush_para()
            flush_list()
        elif line.startswith("## "):
            flush_para()
            flush_list()
            blocks.append({"type": "h", "text": line[3:].strip()})
        elif line.startswith("- "):
            flush_para()
            items.append(line[2:].strip())
        elif line.startswith("> "):
            flush_para()
            flush_list()
            blocks.append({"type": "quote", "text": line[2:].strip()})
        else:
            flush_list()
            para.append(line)
    flush_para()
    flush_list()
    return blocks


@content_bp.route("/blog/<slug>")
def article_detail(slug):
    item = db.pixel_article(slug)
    if not item:
        abort(404)
    blocks = pixel_page_parts(item.body)
    return render_template("blog_detail.html", article=item,
                           blocks=blocks)


@content_bp.route("/news")
def news():
    return render_template("news_list.html", news=db.pixel_news())
