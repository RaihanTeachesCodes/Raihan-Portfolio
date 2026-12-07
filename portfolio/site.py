"""Public pages."""
from flask import Blueprint, abort, redirect, render_template, request, send_from_directory, url_for

from .db import get_db, get_settings, loads_list, uploads_dir

bp = Blueprint("site", __name__)


@bp.app_context_processor
def inject_settings():
    return {"s": get_settings()}


def _rows(sql, *args):
    return get_db().execute(sql, args).fetchall()


@bp.route("/")
def home():
    projects = _rows("SELECT * FROM projects WHERE published = 1 AND featured = 1 ORDER BY sort_order, id")
    logos = _rows("SELECT * FROM logos WHERE image != '' ORDER BY sort_order, id")
    return render_template("index.html", projects=projects, logos=logos, page="home")


@bp.route("/about")
def about():
    return render_template(
        "about.html",
        stats=_rows("SELECT * FROM stats ORDER BY sort_order, id"),
        experience=_rows("SELECT * FROM experience ORDER BY sort_order, id"),
        expertise=_rows("SELECT * FROM expertise ORDER BY sort_order, id"),
        page="about",
    )


@bp.route("/projects")
def projects():
    rows = _rows("SELECT * FROM projects WHERE published = 1 ORDER BY sort_order, id")
    return render_template("projects.html", projects=rows, page="projects")


@bp.route("/projects/<slug>")
def project(slug):
    row = get_db().execute("SELECT * FROM projects WHERE slug = ? AND published = 1", (slug,)).fetchone()
    if row is None:
        abort(404)
    return render_template("single-project.html", p=row, gallery=loads_list(row["gallery"]), page="projects")


@bp.route("/blog")
def blog():
    tag = request.args.get("tag", "").strip()
    category = request.args.get("category", "").strip()
    rows = _rows("SELECT * FROM posts WHERE published = 1 ORDER BY published_at DESC, id DESC")
    if category:
        rows = [r for r in rows if r["category"].lower() == category.lower()]
    if tag:
        rows = [r for r in rows if tag.lower() in (t.strip().lower() for t in r["tags"].split(","))]
    return render_template("blog.html", posts=rows, tag=tag, category=category, page="blog")


@bp.route("/blog/<slug>")
def post(slug):
    posts = _rows("SELECT * FROM posts WHERE published = 1 ORDER BY published_at DESC, id DESC")
    idx = next((i for i, r in enumerate(posts) if r["slug"] == slug), None)
    if idx is None:
        abort(404)
    newer = posts[idx - 1] if idx > 0 else None
    older = posts[idx + 1] if idx + 1 < len(posts) else None

    categories, tags = {}, {}
    for r in posts:
        if r["category"]:
            categories[r["category"]] = categories.get(r["category"], 0) + 1
        for t in r["tags"].split(","):
            if t.strip():
                tags.setdefault(t.strip().lower(), t.strip())
    return render_template(
        "single-blog.html", p=posts[idx], newer=newer, older=older,
        categories=sorted(categories.items()), all_tags=sorted(tags.values(), key=str.lower),
        recent=[r for r in posts[:5] if r["slug"] != slug][:4], page="blog",
    )


@bp.route("/contact")
def contact():
    return render_template("contact.html", page="contact")


@bp.route("/cv")
def cv():
    s = get_settings()
    if not s.get("cv_file"):
        abort(404)
    resp = send_from_directory(uploads_dir(), s["cv_file"], mimetype="application/pdf",
                               download_name=s.get("cv_download_name") or "CV.pdf")
    resp.headers["Cache-Control"] = "no-cache"  # a new CV shows up immediately
    return resp


# ---- old addresses from the static version of the site ----
_OLD = {"index": "site.home", "about": "site.about", "projects": "site.projects", "blog": "site.blog",
        "contact": "site.contact", "single-blog": "site.blog", "single-project": "site.projects"}


@bp.route("/<any(index,about,projects,blog,contact,'single-blog','single-project'):name>.html")
def old_page(name):
    return redirect(url_for(_OLD[name]), 301)


@bp.route("/assets/docs/Raihan_Insan_Habibi_CV_2026.pdf")
def old_cv():
    return redirect(url_for("site.cv"), 301)
