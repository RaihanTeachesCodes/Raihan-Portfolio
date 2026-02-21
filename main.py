import os
from pathlib import Path

from flask import Flask, abort, render_template


BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "Templates"
PRIMARY_STATIC_DIR = BASE_DIR / "Static"
FALLBACK_STATIC_DIR = TEMPLATE_DIR / "assets"


def _has_files(directory: Path) -> bool:
    return directory.exists() and any(directory.rglob("*"))


# Use Static/ if it has files; otherwise use the template bundle's assets/.
STATIC_DIR = PRIMARY_STATIC_DIR if _has_files(PRIMARY_STATIC_DIR) else FALLBACK_STATIC_DIR

app = Flask(
    __name__,
    template_folder=str(TEMPLATE_DIR),
    static_folder=str(STATIC_DIR),
    static_url_path="/assets",
)

PAGE_ALIASES = {
    "index": "index.html",
    "index.html": "index.html",
    "about": "about.html",
    "about.html": "about.html",
    "projects": "projects.html",
    "projects.html": "projects.html",
    "blog": "blog.html",
    "blog.html": "blog.html",
    "contact": "contact.html",
    "contact.html": "contact.html",
    "single-blog": "single-blog.html",
    "single-blog.html": "single-blog.html",
    "single-project": "single-project.html",
    "single-project.html": "single-project.html",
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/<string:page>")
def pages(page: str):
    template_name = PAGE_ALIASES.get(page)
    if template_name is None:
        abort(404)
    return render_template(template_name)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=True,
    )
