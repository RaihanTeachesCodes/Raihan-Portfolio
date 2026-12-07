"""Admin area at /admin: one password, edit everything in content.py."""
import hmac
import json
import re
import secrets
import time
import unicodedata
from functools import wraps

import click
from flask import (Blueprint, abort, flash, jsonify, redirect, render_template, request, send_file,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from .content import COLLECTIONS, SETTINGS_FIELDS, SETTINGS_GROUPS
from .db import get_db, get_settings, loads_list, set_settings
from .media import SHAPES, UploadError, delete_upload, logo_needs_tile, original_path, recrop, save_image, save_pdf
from .sanitize import clean_html

bp = Blueprint("admin", __name__, url_prefix="/admin", cli_group="admin")

MIN_PASSWORD = 10


# ---------- login, CSRF ----------

def _csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


@bp.app_context_processor
def inject_csrf():
    return {"csrf_token": _csrf_token, "shapes": SHAPES}


@bp.before_request
def protect():
    if request.method == "POST":
        sent = request.form.get("csrf") or request.headers.get("X-CSRF-Token", "")
        if not sent or not hmac.compare_digest(sent, session.get("csrf", "")):
            abort(400, "Your session expired. Go back, reload the page and try again.")
    if request.endpoint not in ("admin.login",) and not session.get("admin"):
        return redirect(url_for("admin.login", next=request.full_path.rstrip("?") if request.method == "GET" else None))


@bp.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


@bp.route("/login", methods=["GET", "POST"])
def login():
    pw_hash = get_settings().get("admin_password_hash")
    if request.method == "POST":
        if pw_hash and check_password_hash(pw_hash, request.form.get("password", "")):
            session.clear()
            session.permanent = True
            session["admin"] = True
            _csrf_token()
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/admin") and not nxt.startswith("//") else url_for("admin.dashboard"))
        time.sleep(1)  # slows down password guessing (nginx also rate-limits this page)
        flash("Wrong password.", "error")
    return render_template("admin/login.html", has_password=bool(pw_hash))


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


@bp.route("/password", methods=["GET", "POST"])
def password():
    if request.method == "POST":
        current, new, again = (request.form.get(k, "") for k in ("current", "new", "again"))
        if not check_password_hash(get_settings().get("admin_password_hash", ""), current):
            flash("Your current password is wrong.", "error")
        elif len(new) < MIN_PASSWORD:
            flash(f"Use at least {MIN_PASSWORD} characters.", "error")
        elif new != again:
            flash("The two new passwords don't match.", "error")
        else:
            set_settings({"admin_password_hash": generate_password_hash(new)})
            flash("Password changed.", "ok")
            return redirect(url_for("admin.dashboard"))
    return render_template("admin/password.html")


@bp.cli.command("set-password")
@click.password_option(prompt="New admin password")
def set_password_cmd(password):
    """Set the admin password (use this if you are locked out)."""
    if len(password) < MIN_PASSWORD:
        raise click.ClickException(f"Use at least {MIN_PASSWORD} characters.")
    set_settings({"admin_password_hash": generate_password_hash(password)})
    click.echo("Admin password set.")


# ---------- form handling shared by settings and collections ----------

def _json(raw):
    try:
        return json.loads(raw) if raw else None
    except ValueError:
        return None


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80] or "item"


def _unique_slug(table: str, slug: str, item_id) -> str:
    base, n = slug, 2
    while get_db().execute(f"SELECT 1 FROM {table} WHERE slug = ? AND id IS NOT ?", (slug, item_id)).fetchone():
        slug, n = f"{base}-{n}", n + 1
    return slug


def process_fields(fields, current: dict, table: str | None = None, item_id=None):
    """Read submitted fields. Returns (values, errors, files_to_delete_after_save, new_files)."""
    form, files = request.form, request.files
    values, errors, old_files, new_files = {}, [], [], []
    for f in fields:
        name, kind, label = f["name"], f["type"], f["label"]
        if kind == "checkbox":
            values[name] = 1 if form.get(name) else 0
        elif kind == "number":
            raw = form.get(name, "").strip()
            try:
                values[name] = int(raw or 0)
            except ValueError:
                errors.append(f"{label} must be a whole number.")
        elif kind == "richtext":
            values[name] = clean_html(form.get(name, ""))
        elif kind == "image":
            shape = SHAPES.get(f.get("shape"))
            upload = files.get(name)
            values[name] = current.get(name, "")
            try:
                if upload and upload.filename:
                    values[name] = save_image(upload, shape, _json(form.get(f"{name}__crop")))
                    new_files.append(values[name])
                    old_files.append(current.get(name, ""))
                elif form.get(f"{name}__remove"):
                    values[name] = ""
                    old_files.append(current.get(name, ""))
                elif current.get(name) and _json(form.get(f"{name}__recrop")):
                    values[name] = recrop(current[name], shape, _json(form.get(f"{name}__recrop")))
                    new_files.append(values[name])
                    old_files.append(current[name])
            except UploadError as exc:
                errors.append(f"{label}: {exc}")
        elif kind == "images":
            shape = SHAPES.get(f.get("shape"))
            keep = loads_list(current.get(name, "[]"))
            removed = set(form.getlist(f"{name}__remove"))
            old_files += [x for x in keep if x in removed]
            keep = [x for x in keep if x not in removed]
            recrops = _json(form.get(f"{name}__recrop")) or {}
            for i, img in enumerate(keep):
                if isinstance(recrops, dict) and isinstance(recrops.get(img), dict):
                    try:
                        keep[i] = recrop(img, shape, recrops[img])
                        new_files.append(keep[i])
                        old_files.append(img)
                    except UploadError as exc:
                        errors.append(f"{label}: {exc}")
            crops = _json(form.get(f"{name}__crops")) or []
            uploads = [u for u in files.getlist(name) if u and u.filename]
            for i, upload in enumerate(uploads):
                crop = crops[i] if isinstance(crops, list) and i < len(crops) else None
                try:
                    keep.append(save_image(upload, shape, crop))
                    new_files.append(keep[-1])
                except UploadError as exc:
                    errors.append(f"{label} ({upload.filename}): {exc}")
            values[name] = json.dumps(keep)
        elif kind == "slug":
            values[name] = slugify(form.get(name, "").strip() or form.get("title", ""))
            if table:
                values[name] = _unique_slug(table, values[name], item_id)
        else:
            value = form.get(name, "").strip()
            if kind == "date":
                value = value if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else time.strftime("%Y-%m-%d")
            if kind == "url" and value and not re.match(r"^https?://", value):
                errors.append(f"{label} must start with https://")
            values[name] = value
        if f["required"] and kind not in ("checkbox", "number") and not values.get(name):
            errors.append(f"{label} is required.")
    if errors:  # don't leave orphaned uploads behind when nothing is saved
        for n in new_files:
            delete_upload(n)
    return values, errors, old_files


def _form_data(fields, current: dict) -> dict:
    """Values to redisplay: what was submitted, or what is stored."""
    if request.method != "POST":
        return dict(current)
    data = dict(current)
    for f in fields:
        if f["type"] in ("text", "textarea", "url", "date", "slug", "richtext", "number"):
            data[f["name"]] = request.form.get(f["name"], "")
        elif f["type"] == "checkbox":
            data[f["name"]] = 1 if request.form.get(f["name"]) else 0
    return data


# ---------- pages ----------

@bp.route("/")
def dashboard():
    db = get_db()
    counts = {k: db.execute(f"SELECT COUNT(*) FROM {k}").fetchone()[0] for k in COLLECTIONS}
    drafts = db.execute("SELECT COUNT(*) FROM posts WHERE published = 0").fetchone()[0]
    return render_template("admin/dashboard.html", collections=COLLECTIONS, counts=counts, drafts=drafts)


@bp.route("/content", methods=["GET", "POST"])
def settings():
    current = get_settings()
    fields = list(SETTINGS_FIELDS.values())
    if request.method == "POST":
        values, errors, old_files = process_fields(fields, current)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            set_settings({k: str(v) for k, v in values.items()})
            for name in old_files:
                delete_upload(name)
            flash("Saved. The site is updated.", "ok")
            return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html", groups=SETTINGS_GROUPS, data=_form_data(fields, current))


@bp.route("/cv", methods=["GET", "POST"])
def cv():
    s = get_settings()
    if request.method == "POST":
        upload = request.files.get("cv")
        if not upload or not upload.filename:
            flash("Choose a PDF first.", "error")
        else:
            try:
                name = save_pdf(upload)
            except UploadError as exc:
                flash(str(exc), "error")
            else:
                download = re.sub(r"[^A-Za-z0-9._-]+", "_", upload.filename).strip("._") or "CV.pdf"
                if not download.lower().endswith(".pdf"):
                    download += ".pdf"
                old = s.get("cv_file", "")
                set_settings({"cv_file": name, "cv_download_name": download})
                delete_upload(old)
                flash("New CV uploaded. The download button now gives this file.", "ok")
                return redirect(url_for("admin.cv"))
    return render_template("admin/cv.html")


@bp.route("/upload", methods=["POST"])
def upload():
    """Images inserted into blog posts / descriptions from the editor."""
    f = request.files.get("image")
    if not f or not f.filename:
        return jsonify(error="No file"), 400
    try:
        name = save_image(f)
    except UploadError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(url=f"/media/{name}")


def _collection(key):
    spec = COLLECTIONS.get(key)
    if spec is None:
        abort(404)
    return spec


@bp.route("/original/<name>")
def original(name):
    """Full-size image for the crop tool. Kept private: originals may show what you cropped out."""
    path = original_path(name)
    if path is None:
        abort(404)
    return send_file(path, mimetype="image/webp", max_age=0)


@bp.route("/<key>")
def list_items(key):
    spec = _collection(key)
    rows = get_db().execute(f"SELECT * FROM {key} ORDER BY {spec['order']}").fetchall()
    return render_template("admin/list.html", key=key, spec=spec, rows=rows)


@bp.route("/<key>/new", methods=["GET", "POST"])
@bp.route("/<key>/<int:item_id>", methods=["GET", "POST"])
def edit_item(key, item_id=None):
    spec = _collection(key)
    db = get_db()
    if item_id is None:
        current = {"published": 1 if key == "projects" else 0, "featured": 1, "gallery": "[]",
                   "published_at": time.strftime("%Y-%m-%d")}
    else:
        row = db.execute(f"SELECT * FROM {key} WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            abort(404)
        current = dict(row)

    if request.method == "POST":
        values, errors, old_files = process_fields(spec["fields"], current, key, item_id)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            if key == "logos" and values.get("image") and values["image"] != current.get("image"):
                values["tile"] = int(logo_needs_tile(values["image"]))
            cols = list(values)
            if item_id is None:
                cur = db.execute(f"INSERT INTO {key} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                                 [values[c] for c in cols])
                item_id = cur.lastrowid
            else:
                sets = ", ".join(f"{c} = ?" for c in cols)
                if key in ("posts", "projects"):
                    sets += ", updated_at = datetime('now')"
                db.execute(f"UPDATE {key} SET {sets} WHERE id = ?", [values[c] for c in cols] + [item_id])
            db.commit()
            for name in old_files:
                delete_upload(name)
            flash("Saved.", "ok")
            if request.form.get("then") == "list":
                return redirect(url_for("admin.list_items", key=key))
            return redirect(url_for("admin.edit_item", key=key, item_id=item_id))

    data = _form_data(spec["fields"], current)
    view_url = spec.get("view", "").format(**current) if current.get("slug") else ""
    return render_template("admin/edit.html", key=key, spec=spec, data=data, item_id=item_id, view_url=view_url)


@bp.route("/<key>/<int:item_id>/delete", methods=["POST"])
def delete_item(key, item_id):
    spec = _collection(key)
    db = get_db()
    row = db.execute(f"SELECT * FROM {key} WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        abort(404)
    db.execute(f"DELETE FROM {key} WHERE id = ?", (item_id,))
    db.commit()
    for f in spec["fields"]:
        if f["type"] == "image":
            delete_upload(row[f["name"]])
        elif f["type"] == "images":
            for name in loads_list(row[f["name"]]):
                delete_upload(name)
    flash(f"Deleted the {spec['singular']}.", "ok")
    return redirect(url_for("admin.list_items", key=key))
