"""Command line for the project Agent registry and local plans."""
import json
from pathlib import Path

from . import db, operations


def configure(commands):
    agents = commands.add_parser("agent").add_subparsers(dest="action", required=True)
    agents.add_parser("list")
    state = agents.add_parser("configure")
    state.add_argument("id")
    state.add_argument("state", choices=("enabled", "disabled", "paused"))
    state.add_argument("--model")
    team = commands.add_parser("team").add_subparsers(dest="action", required=True)
    submit = team.add_parser("submit")
    for field in ("store", "target", "key"):
        submit.add_argument(field)
    submit.add_argument("plan", type=Path)
    submit.add_argument("--priority", type=int, default=0)
    team.add_parser("status")
    experience = team.add_parser("promote")
    for field in ("source", "review", "correction", "evidence"):
        experience.add_argument(field)
    experience.add_argument("--days", type=int, default=90)
    team.add_parser("disable-experience").add_argument("id", type=int)
    team.add_parser("console").add_argument("--port", type=int, default=8878)
    team.add_parser("cancel").add_argument("id")


def snapshot():
    with db.connect() as connection:
        return {
            "agents": operations.registry(),
            "tasks": rows(connection, """SELECT s.id,s.agent,s.parent_id,s.kind,s.state,s.checkpoint,
                s.result,s.verification FROM scheduled_tasks s ORDER BY s.rowid DESC LIMIT 100"""),
            "dependencies": rows(connection, """SELECT d.* FROM task_dependencies d
                WHERE d.task_id IN (SELECT id FROM scheduled_tasks ORDER BY rowid DESC LIMIT 100)"""),
            "usage": rows(connection, """SELECT day,sum(tokens) AS recorded_tokens,
                sum(CASE WHEN tokens IS NULL THEN reserved_tokens ELSE 0 END) AS reserved_unknown_tokens
                FROM scheduled_attempts GROUP BY day ORDER BY day DESC LIMIT 30"""),
            "experience": rows(connection, """SELECT id,source_task,review_task,operation,verified_at,
                expires,disabled FROM verified_experience ORDER BY id DESC LIMIT 50"""),
        }


def rows(connection, query):
    return [dict(row) for row in connection.execute(query)]


def run(args):
    db.migrate()
    if args.command == "agent":
        if args.action == "list":
            return operations.registry()
        operations.configure(args.id, args.state, args.model)
    elif args.action == "status":
        from . import broker

        result = snapshot()
        try:
            result["browser"] = broker.rpc("default", "status")
        except (OSError, ValueError):
            result["browser"] = {"state": "UNKNOWN"}
        return result
    elif args.action == "submit":
        return operations.submit(args.store, args.target, args.key,
                                 json.loads(args.plan.read_text(encoding="utf-8")), args.priority)
    elif args.action == "promote":
        return {"id": operations.promote(args.source, args.review, args.correction, args.evidence, args.days)}
    elif args.action in {"disable-experience", "cancel"}:
        with db.connect() as connection:
            query = ("UPDATE verified_experience SET disabled=1 WHERE id=?" if args.action == "disable-experience"
                     else "UPDATE scheduled_tasks SET state='CANCELLED' WHERE id=? AND state IN ('PENDING','WAITING_FOR_HUMAN')")
            if connection.execute(query, (args.id,)).rowcount != 1:
                raise ValueError("No eligible record")
    elif args.action == "console":
        from .console import serve

        serve(args.port)
