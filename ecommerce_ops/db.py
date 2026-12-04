from contextlib import contextmanager, closing
from pathlib import Path
import sqlite3

from .local import ROOT, RUN, lock, now

DATABASE = RUN / "database/operations.sqlite3"


@contextmanager
def connect(path=None):
    with closing(sqlite3.connect(path or DATABASE)) as connection, connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        yield connection


def migrate():
    with lock("database"), connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied TEXT NOT NULL)")
        for path in sorted((ROOT / "ecommerce_ops/migrations").glob("*.sql")):
            if db.execute("SELECT 1 FROM schema_migrations WHERE version=?", (path.stem,)).fetchone():
                continue
            db.executescript("BEGIN IMMEDIATE;\n" + path.read_text(encoding="utf-8"))
            db.execute("INSERT INTO schema_migrations VALUES (?, ?)", (path.stem, now()))
            db.commit()


def transfer(name, restore=False):
    if Path(name).name != name or not name.endswith(".sqlite3"):
        raise ValueError("Specify a .sqlite3 filename in .runtime/backups/")
    snapshot = RUN / "backups" / name
    with lock("database"):
        if restore:
            if not snapshot.is_file():
                raise ValueError("Backup does not exist")
            source, destination = snapshot, DATABASE
        else:
            if snapshot.exists():
                raise ValueError("Backup already exists")
            source, destination = DATABASE, snapshot
        if not source.is_file():
            raise ValueError("Source database does not exist")
        with connect(source) as db, connect(destination) as target:
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise RuntimeError("Database integrity check failed")
            current = {row[0] for row in db.execute("SELECT version FROM schema_migrations")}
            known = {path.stem for path in (ROOT / "ecommerce_ops/migrations").glob("*.sql")}
            if not current or current - known:
                raise RuntimeError("Unknown database migration")
            db.backup(target)


def resume(task):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM operation_tasks WHERE id=?", (task,)).fetchone()
        if not row or row["state"] in {"verified", "cancelled", "completed"}:
            raise ValueError("No resumable task")
        if row["state"] == "reconcile":
            return dict(row)
        moment = now()
        if row["state"] == "waiting_for_human" and row["level"] <= 1:
            db.execute("UPDATE operation_tasks SET state='in_progress', updated=? WHERE id=?", (moment, task))
            db.execute("INSERT INTO operation_events(task_id, occurred, event, evidence) VALUES (?, ?, ?, ?)",
                       (task, moment, "resume", "Operator released the background task after human review"))
            return dict(row) | {"state": "in_progress", "updated": moment}
        db.execute("UPDATE operation_tasks SET state='reconcile', updated=? WHERE id=?", (moment, task))
        db.execute("INSERT INTO operation_events(task_id, occurred, event, evidence) VALUES (?, ?, ?, ?)",
                   (task, moment, "resume", "Read current platform state before further action"))
        return dict(row) | {"state": "reconcile", "updated": moment}


def register_store(store_id, platform, external_id, profile, currency, timezone):
    import re
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    from .browser import paths

    paths(profile)
    if not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("Expected ISO 4217 currency code")
    try:
        ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown timezone or system timezone database unavailable") from exc
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO browser_profiles VALUES (?)", (profile,))
        db.execute("INSERT INTO stores VALUES (?, ?, ?, ?, ?, ?)",
                   (store_id, platform, external_id, profile, currency, timezone))


def add_task(task, store, target, action, impact, level):
    with connect() as db:
        db.execute("""INSERT INTO operation_tasks(id, store_id, target, action, impact, level, updated)
                      VALUES (?, ?, ?, ?, ?, ?, ?)""",
                   (task, store, target, action, impact, level, now()))


def bind_tab(task, profile, target):
    from .browser import HTTP, endpoint
    import json

    url, _ = endpoint(profile)
    with HTTP.open(url + "/json/list", timeout=3) as response:
        matches = {page["id"] for page in json.load(response) if page["type"] == "page"}
    if target not in matches:
        raise ValueError("Target is absent from the verified Chrome instance")
    with connect() as db:
        row = db.execute("""SELECT stores.profile FROM stores JOIN operation_tasks
                            ON stores.id=operation_tasks.store_id WHERE operation_tasks.id=?""",
                         (task,)).fetchone()
        if not row or row["profile"] != profile:
            raise ValueError("Profile does not match the task's store")
        db.execute("""INSERT INTO tab_bindings VALUES (?, ?, ?)
                      ON CONFLICT(task_id) DO UPDATE SET target_id=excluded.target_id""",
                   (profile, target, task))


def permitted(level, scope, approval=None, at=None):
    """Policy for structured operations. Arbitrary MCP inputs have no business semantics."""
    if level in (0, 1):
        return True
    return (level == 2 and bool(approval) and approval["scope"] == scope
            and bool(approval["approved_by"]) and not approval["consumed"]
            and approval["expires"] > (at or now()))
