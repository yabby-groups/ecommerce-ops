"""Select actionable inputs for the Ubuntu operations cycle without loading a model."""

import json
import sys
from datetime import date, datetime
from pathlib import Path
from sqlite3 import connect

mode = sys.argv[1]
company = Path("workspace/company.md")
if company.is_file():
    profile = company.read_text()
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

database = Path(".runtime/database/operations.sqlite3")
if database.is_file():
    with connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "operation_tasks" in tables:
            schedule_filter = (
                "AND NOT EXISTS (SELECT 1 FROM scheduled_tasks s WHERE s.id=t.id AND "
                "(s.state NOT IN ('PENDING', 'RUNNING') OR s.due > ?))"
                if "scheduled_tasks" in tables else ""
            )
            parameters = (datetime.now().timestamp(),) if schedule_filter else ()
            for row in db.execute(
                "SELECT id, updated FROM operation_tasks t "
                "WHERE lower(state) IN ('ready','pending','running','in_progress') "
                "AND level <= 1 " + schedule_filter + " ORDER BY id",
                parameters,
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
