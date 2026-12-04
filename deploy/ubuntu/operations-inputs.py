"""Select actionable inputs for the Ubuntu operations cycle without loading a model."""

import csv
import io
import json
import sys
from contextlib import closing
from datetime import date
from pathlib import Path
from sqlite3 import connect

TASK_FILTER = """
    lower(state) IN ('ready','pending','running','in_progress')
    AND level <= 1
"""

database = Path(".runtime/database/operations.sqlite3")


def queue_filter(db):
    has_queue = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='scheduled_tasks'"
    ).fetchone()
    return " AND NOT EXISTS (SELECT 1 FROM scheduled_tasks s WHERE s.id=t.id)" if has_queue else ""


def select_task(selection):
    if not database.is_file():
        return
    with closing(connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if not db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='operation_tasks'"
        ).fetchone():
            return
        filters = TASK_FILTER + queue_filter(db)
        # Only this entry point writes the operations continuation prefix.
        rows = db.execute(
            "SELECT id, updated, store_id, target, action, impact, level, checkpoint, state "
            "FROM operation_tasks t WHERE " + filters + " ORDER BY updated, id"
        )
        today = date.today().isoformat()
        for row in rows:
            task = dict(zip(("id", "updated", "store_id", "target", "action", "impact",
                             "level", "checkpoint", "state"), row))
            next_date = task["checkpoint"].removeprefix("operations-continue ").split(" ", 1)[0]
            if task["checkpoint"].startswith("operations-continue ") and next_date > today:
                continue
            selection.write_text(json.dumps(task, ensure_ascii=False) + "\n", encoding="utf-8")
            return


def validate_completion(task, result, receipt):
    artifacts = receipt.get("artifacts")
    if not isinstance(artifacts, list) or (not artifacts and not task["action"].startswith("verify-only ")):
        raise ValueError("The task requires a deliverable")
    for field in ("result", "evidence"):
        if not isinstance(receipt.get(field), str) or not receipt[field].strip():
            raise ValueError(f"Missing completion {field}")
    directory = result.parent.resolve() / "artifacts"
    for name in artifacts:
        path = (directory / name).resolve()
        if Path(name).is_absolute() or not path.is_relative_to(directory) or directory.is_symlink() or not path.is_file():
            raise ValueError(f"Invalid deliverable path: {name}")
        content = path.read_text(encoding="utf-8")
        if not content.strip() or "\0" in content:
            raise ValueError(f"Empty or invalid deliverable: {name}")
        if path.suffix.lower() == ".csv":
            rows = list(csv.reader(io.StringIO(content), strict=True))
            if len(rows) < 2 or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
                raise ValueError(f"CSV needs a header and data rows: {name}")
        elif path.suffix.lower() == ".json":
            if not json.loads(content):
                raise ValueError(f"Empty JSON deliverable: {name}")
        elif path.suffix.lower() not in {".md", ".txt"}:
            raise ValueError(f"Unsupported automatic deliverable format: {name}")


def finish_task(selection, result):
    task = json.loads(selection.read_text(encoding="utf-8"))
    status, _, body = result.read_text(encoding="utf-8").partition("\n")
    due = ""
    if status == "CONTINUE":
        due, _, body = body.partition("\n")
    receipt = json.loads(body)
    if not isinstance(receipt, dict) or receipt.get("task_id") != task["id"]:
        raise ValueError("Receipt must identify the selected task")
    if status == "COMPLETE":
        validate_completion(task, result, receipt)
    state = {"COMPLETE": "completed", "CONTINUE": "in_progress",
             "WAITING_FOR_HUMAN": "waiting_for_human"}[status]
    checkpoint = f"operations-continue {date.fromisoformat(due).isoformat()} {result}" if status == "CONTINUE" else str(result)
    update_task(task, state, checkpoint)


def update_task(task, state, checkpoint):
    with closing(connect(database.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
        changed = db.execute(
            "UPDATE operation_tasks AS t SET state=?, checkpoint=?, "
            "updated=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND updated=? "
            "AND state=? AND checkpoint=? AND store_id=? AND target=? AND action=? AND impact=? AND level=? AND "
            + TASK_FILTER + queue_filter(db),
            (state, checkpoint, *(task[key] for key in
              ("id", "updated", "state", "checkpoint", "store_id", "target", "action", "impact", "level"))),
        )
        if changed.rowcount != 1:
            raise RuntimeError("Operation task changed during the run")


mode = sys.argv[1]
if mode == "select-task":
    select_task(Path(sys.argv[2]))
    sys.exit()
if mode == "finish-task":
    finish_task(Path(sys.argv[2]), Path(sys.argv[3]))
    sys.exit()
if mode == "retry-task":
    task = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    update_task(task, task["state"], task["checkpoint"])
    sys.exit()

company = Path("workspace/company.md")
if company.is_file():
    profile = company.read_text(encoding="utf-8")
    for line in profile.splitlines():
        fields = [field.strip() for field in line.strip().strip("|").split("|")]
        if len(fields) >= 3 and fields[0] == "经营目标、基准、负责人及复盘周期":
            if fields[1].upper() not in {"", "-", "UNKNOWN", "待确认", "未确认"}:
                print(company, company.stat().st_mtime_ns)
            break
    else:
        # Existing free-form company records can require semantic triage.
        if profile.strip():
            print(f"{company} {company.stat().st_mtime_ns} (confirm whether it contains actionable work)")

if database.is_file():
    with closing(connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "operation_tasks" in tables and "--exclude-tasks" not in sys.argv:
            for row in db.execute(
                "SELECT id, updated FROM operation_tasks t WHERE "
                + TASK_FILTER + queue_filter(db) + " ORDER BY id"
            ):
                print("operation_tasks", json.dumps(row))
        if "followups" in tables:
            for row in db.execute(
                """SELECT id, due, observed_at FROM followups
                   WHERE coalesce(lower(json_extract(payload, '$.state')),
                                  lower(json_extract(payload, '$.status')), '') NOT IN
                       ('complete','completed','done','cancelled','canceled','closed','waiting_for_human')
                   AND (date(due) IS NULL OR date(substr(due,1,10)) <= date(?))
                   ORDER BY due, id""",
                (date.today().isoformat(),),
            ):
                print("followups", json.dumps(row))
        if mode == "weekly" and "daily_metrics" in tables:
            row = db.execute(
                """SELECT count(*), max(observed_at) FROM daily_metrics
                   WHERE date(substr(observed_at,1,10)) >= date(?, '-7 days')""",
                (date.today().isoformat(),),
            ).fetchone()
            if row[0]:
                print("daily_metrics", json.dumps(row))
