import os
import re
import secrets
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, send_from_directory
from markupsafe import Markup, escape
from werkzeug.middleware.proxy_fix import ProxyFix

from . import db

BASE_DIR = Path(__file__).resolve().parent.parent


def _secret_key(data_dir: Path) -> str:
    """Use SECRET_KEY from the environment, or a random key kept in the data folder."""
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = data_dir / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
        path.chmod(0o600)
    return path.read_text().strip()


def create_app() -> Flask:
    data_dir = Path(os.getenv("PORTFOLIO_DATA_DIR", BASE_DIR / "instance"))
    data_dir.mkdir(parents=True, exist_ok=True)
    insecure = os.getenv("PORTFOLIO_INSECURE_COOKIES") == "1"  # only for http://localhost testing

    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "Templates"),
        static_folder=str(BASE_DIR / "Templates" / "assets"),
        static_url_path="/assets",
    )
    app.config.update(
        DATA_DIR=str(data_dir),
        ASSETS_DIR=str(BASE_DIR / "Templates" / "assets"),
        SECRET_KEY=_secret_key(data_dir),
        MAX_CONTENT_LENGTH=40 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=not insecure,
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    )
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.teardown_appcontext(db.close_db)

    _register_filters(app)

    from .site import bp as site_bp
    from .admin import bp as admin_bp

    app.register_blueprint(site_bp)
    app.register_blueprint(admin_bp)

    @app.route("/media/<path:name>")
    def media(name):
        # In production nginx serves /media directly; this is the fallback for local runs.
        return send_from_directory(db.uploads_dir(), name, max_age=7 * 86400)

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        return resp

    db.init_db(app)
    return app


def _register_filters(app: Flask):
    @app.template_filter("media")
    def media_url(name: str) -> str:
        return f"/media/{name}" if name else ""

    @app.template_filter("highlight")
    def highlight(text: str) -> Markup:
        """*words* -> <span>words</span> (the template's accent colour); everything else escaped."""
        return Markup(re.sub(r"\*(.+?)\*", r"<span>\1</span>", str(escape(text or ""))))

    @app.template_filter("tel")
    def tel(phone: str) -> str:
        return re.sub(r"[^\d+]", "", phone or "")

    @app.template_filter("bare_url")
    def bare_url(url: str) -> str:
        return re.sub(r"^https?://(www\.)?", "", url or "").rstrip("/")

    @app.template_filter("nice_date")
    def nice_date(value: str) -> str:
        try:
            return date.fromisoformat(value[:10]).strftime("%-d %b %Y")
        except (TypeError, ValueError):
            return value or ""

    app.add_template_filter(db.loads_list, "fromjson")

    @app.template_filter("tag_list")
    def tag_list(value: str) -> list:
        return [t.strip() for t in (value or "").split(",") if t.strip()]
