"""SQLite storage for all editable portfolio content.

The database lives in the data directory (PORTFOLIO_DATA_DIR), never in the
code folder, so a deploy (git reset) cannot wipe content edited in the admin.
"""
import fcntl
import json
import sqlite3
from pathlib import Path

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS posts (
    id           INTEGER PRIMARY KEY,
    slug         TEXT NOT NULL UNIQUE,
    title        TEXT NOT NULL,
    eyebrow      TEXT NOT NULL DEFAULT '',
    category     TEXT NOT NULL DEFAULT '',
    excerpt      TEXT NOT NULL DEFAULT '',
    cover        TEXT NOT NULL DEFAULT '',
    body         TEXT NOT NULL DEFAULT '',
    tags         TEXT NOT NULL DEFAULT '',
    published    INTEGER NOT NULL DEFAULT 0,
    published_at TEXT NOT NULL DEFAULT (date('now')),
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS projects (
    id           INTEGER PRIMARY KEY,
    slug         TEXT NOT NULL UNIQUE,
    title        TEXT NOT NULL,
    category     TEXT NOT NULL DEFAULT '',
    summary      TEXT NOT NULL DEFAULT '',
    cover        TEXT NOT NULL DEFAULT '',
    year         TEXT NOT NULL DEFAULT '',
    client       TEXT NOT NULL DEFAULT '',
    services     TEXT NOT NULL DEFAULT '',
    project_type TEXT NOT NULL DEFAULT '',
    link_url     TEXT NOT NULL DEFAULT '',
    body         TEXT NOT NULL DEFAULT '',
    gallery      TEXT NOT NULL DEFAULT '[]',
    featured     INTEGER NOT NULL DEFAULT 1,
    published    INTEGER NOT NULL DEFAULT 1,
    sort_order   INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS experience (
    id          INTEGER PRIMARY KEY,
    date_range  TEXT NOT NULL DEFAULT '',
    org         TEXT NOT NULL DEFAULT '',
    role        TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS stats (
    id         INTEGER PRIMARY KEY,
    number     INTEGER NOT NULL DEFAULT 0,
    label      TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS expertise (
    id          INTEGER PRIMARY KEY,
    icon        TEXT NOT NULL DEFAULT 'ri-star-line',
    title       TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS logos (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL DEFAULT '',
    image      TEXT NOT NULL DEFAULT '',
    tile       INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0
);
"""


def data_dir() -> Path:
    return Path(current_app.config["DATA_DIR"])


def uploads_dir() -> Path:
    return data_dir() / "uploads"


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        conn = sqlite3.connect(data_dir() / "portfolio.db", timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(app):
    """Create folders and tables, and seed the original content on first run.

    Several gunicorn workers start at once, so a file lock makes sure only one
    of them seeds.
    """
    root = Path(app.config["DATA_DIR"])
    (root / "uploads").mkdir(parents=True, exist_ok=True)
    with open(root / ".init.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with app.app_context():
            conn = get_db()
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(SCHEMA)
            _migrate(conn)
            seeded = conn.execute("SELECT 1 FROM settings WHERE key = 'seeded'").fetchone()
            if not seeded:
                from .seed import seed

                seed(conn)
                conn.execute("INSERT INTO settings (key, value) VALUES ('seeded', '1')")
            conn.commit()
            close_db()


def _migrate(conn):
    """Bring databases made by older versions up to date."""
    logo_cols = {r["name"] for r in conn.execute("PRAGMA table_info(logos)")}
    if "tile" not in logo_cols:
        from .media import SHAPES, UploadError, delete_upload, logo_needs_tile, recrop

        conn.execute("ALTER TABLE logos ADD COLUMN tile INTEGER NOT NULL DEFAULT 0")
        for row in conn.execute("SELECT id, image FROM logos").fetchall():
            image = row["image"]
            try:  # logos uploaded before trimming existed: cut away their empty borders
                trimmed = recrop(image, SHAPES["logo"], None)
            except UploadError:
                trimmed = None
            if trimmed:
                conn.execute("UPDATE logos SET image = ? WHERE id = ?", (trimmed, row["id"]))
                delete_upload(image)
                image = trimmed
            conn.execute("UPDATE logos SET tile = ? WHERE id = ?", (int(logo_needs_tile(image)), row["id"]))


# ---- settings (simple key/value content) ----

def get_settings() -> dict:
    if "settings" not in g:
        rows = get_db().execute("SELECT key, value FROM settings").fetchall()
        g.settings = {r["key"]: r["value"] for r in rows}
    return g.settings


def set_settings(values: dict):
    conn = get_db()
    conn.executemany(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        [(k, v) for k, v in values.items()],
    )
    conn.commit()
    g.pop("settings", None)


def loads_list(value: str) -> list:
    try:
        data = json.loads(value or "[]")
    except ValueError:
        return []
    return data if isinstance(data, list) else []
