"""Select actionable inputs for the Ubuntu operations cycle without loading a model."""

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


def finish_task(selection, result):
    task = json.loads(selection.read_text(encoding="utf-8"))
    with result.open(encoding="utf-8") as stream:
        status = stream.readline().strip()
        due = stream.readline().strip()
    state = {"COMPLETE": "completed", "CONTINUE": "in_progress",
             "WAITING_FOR_HUMAN": "waiting_for_human"}[status]
    checkpoint = f"operations-continue {date.fromisoformat(due).isoformat()} {result}" if status == "CONTINUE" else str(result)
    with closing(connect(database.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
        changed = db.execute(
            "UPDATE operation_tasks AS t SET state=?, checkpoint=?, "
            "updated=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND updated=? "
            "AND state=? AND checkpoint=? AND " + TASK_FILTER + queue_filter(db),
            (state, checkpoint, task["id"], task["updated"], task["state"], task["checkpoint"]),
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
