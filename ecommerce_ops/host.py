"""Dedicated Ubuntu host entry points. Standard cross-platform CLI remains available."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

import psutil

from . import broker, browser, configuration, db, host_backup, scheduler
from .local import ROOT, RUN, lock, setup


def supervise_browser():
    desktop = os.getenv("ECOMMERCE_OPS_DESKTOP")
    if os.geteuid() == 0 or not (os.getenv("DISPLAY") or (desktop == "wayland" and os.getenv("WAYLAND_DISPLAY"))):
        raise ValueError("Chrome requires the ordinary operator's graphical session")
    if desktop and not scheduler.desktop_session("session-alive"):
        return
    browser.start()
    process, _, _ = browser.identity()
    failures = 0
    signal.signal(signal.SIGTERM, scheduler.stop)
    while not scheduler.STOP:
        time.sleep(3)
        if desktop and not scheduler.desktop_session("session-alive"):
            break
        if not process.is_running() or process.status() == psutil.STATUS_ZOMBIE:
            raise RuntimeError("Chrome exited")
        try:
            browser.endpoint()
            failures = 0
        except (OSError, RuntimeError, ValueError, IndexError):
            failures += 1
            if failures >= 3:
                # The enclosing service terminates the old Chrome process tree.
                raise RuntimeError("Chrome endpoint failed three readiness probes")
    browser.stop("default")


def check_profile_idle():
    profile, _ = browser.paths("default")
    try:
        binary = browser.chrome_path()
    except RuntimeError:
        binary = None
    if binary and any(browser.owned(process, profile, binary) for process in psutil.process_iter()):
        raise ValueError("Stop the project Chrome before changing its service owner")


def activate_browser():
    from .cdp import activate_page

    activate_page(browser.endpoint()[0])


def status():
    with db.connect() as connection:
        counts = {row[0]: row[1] for row in connection.execute("SELECT state,count(*) FROM scheduled_tasks GROUP BY state")}
        current = [row[0] for row in connection.execute("SELECT id FROM scheduled_tasks WHERE state='RUNNING'")]
        recent = [dict(row) for row in connection.execute("""SELECT id,task_id,state,tokens,evidence
                                      FROM scheduled_attempts ORDER BY id DESC LIMIT 5""")]
    try:
        chrome = browser.status("default")
        chrome["instance"] = browser.identity()[2]["pid"]
        del chrome["url"]
    except (OSError, RuntimeError, ValueError, IndexError):
        chrome = {"state": "BLOCKED"}
    try:
        broker_status = broker.rpc("default", "status")
    except (OSError, ValueError):
        broker_status = {"state": "BLOCKED"}
    return {
        "broker": broker_status,
        "project": str(ROOT), "chrome": chrome, "devtools_mcp": "UNKNOWN until an actual MCP call",
        "codex_authenticated": scheduler.auth_ready(), "dispatch_paused": scheduler.PAUSE.exists(),
        "human_takeover": browser.paused("default"), "tasks": counts, "running_task_ids": current, "recent": recent,
        "disk_free": shutil.disk_usage(ROOT).free, "memory_available": psutil.virtual_memory().available,
    }


def diagnostic():
    with sqlite3.connect(f"file:{db.DATABASE}?mode=ro", uri=True) as connection:
        counts = dict(connection.execute("SELECT state,count(*) FROM scheduled_tasks GROUP BY state"))
    return {"tasks": counts, "dispatch_paused": scheduler.PAUSE.exists(),
            "human_takeover": browser.paused("default")}


def check_isolation():
    from .cdp import node

    if not Path(sys.executable).absolute().is_relative_to(ROOT / ".venv"):
        raise ValueError("Python entry point must be in the project virtual environment")
    for path in (RUN, db.DATABASE, node(),
                 configuration.SETTINGS, ROOT / "node_modules", scheduler.CODEX,
                 ROOT / ".agents/skills", ROOT / "workspace", RUN / "logs"):
        if not path.resolve(strict=True).is_relative_to(ROOT):
            raise ValueError("Runtime path leaves the checkout")
    scheduler.capabilities()


def queue(args):
    if args.action == "add":
        return {"id": scheduler.enqueue(args)}
    if args.action in {"pause", "continue"}:
        with lock("scheduler-dispatch"):
            if args.action == "pause":
                scheduler.PAUSE.touch()
            else:
                scheduler.PAUSE.unlink(missing_ok=True)
        return
    if args.action == "handoff":
        with lock("scheduler-dispatch"):
            scheduler.PAUSE.touch()
        browser.handoff("default", True)
        return
    if args.action == "release":
        browser.handoff("default", False)
        return
    with db.connect() as connection:
        if args.action == "list":
            return [dict(row) for row in connection.execute("""SELECT id,kind,state,priority,attempts,checkpoint,
                                                               result,verification FROM scheduled_tasks ORDER BY due""")]
        state = "CANCELLED" if args.action == "cancel" else "PENDING"
        allowed = ("PENDING", "PAUSED", "WAITING_FOR_HUMAN", "UNKNOWN", "FAILED") if args.action == "cancel" else (
            "PAUSED", "WAITING_FOR_HUMAN", "UNKNOWN", "FAILED")
        placeholders = ",".join("?" for _ in allowed)
        updated = connection.execute(f"""UPDATE scheduled_tasks SET state=?, due=?, attempts=0
                                        WHERE id=? AND state IN ({placeholders})""",
                                     (state, time.time(), args.id, *allowed))
        if updated.rowcount != 1:
            raise ValueError("No eligible task. Drain running work and verify the checkpoint first.")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("browser-service", "status", "check-profile-idle", "activate-browser", "diagnostic", "check-isolation"):
        commands.add_parser(action)
    worker = commands.add_parser("worker")
    worker.add_argument("--daily-runs", type=int, default=int(os.getenv("ECO_DAILY_RUNS", "8")))
    worker.add_argument("--daily-tokens", type=int, default=int(os.getenv("ECO_DAILY_TOKENS", "120000")))
    backup = commands.add_parser("backup")
    backup.add_argument("--destination", default=os.getenv("ECO_BACKUP_DIR", str(RUN / "backups/host")))
    backup.add_argument("--keep", type=int, default=int(os.getenv("ECO_BACKUP_KEEP", "7")))
    backup.add_argument("--bytes", type=int, default=int(os.getenv("ECO_BACKUP_BYTES", str(5 * 1024**3))))
    verify = commands.add_parser("verify-backup")
    verify.add_argument("folder", type=Path)
    schedule = commands.add_parser("queue").add_subparsers(dest="action", required=True)
    for action in ("list", "pause", "continue", "handoff", "release"):
        schedule.add_parser(action)
    for action in ("resume", "cancel"):
        schedule.add_parser(action).add_argument("id")
    add = schedule.add_parser("add")
    add.add_argument("kind", choices=sorted(set(scheduler.SKILLS) | scheduler.workflows.definitions().keys()))
    add.add_argument("store")
    add.add_argument("url")
    add.add_argument("--input", default="")
    add.add_argument("--market", default="")
    add.add_argument("--account-type", default="")
    for name, default in (("priority", 0), ("period", 0), ("delay", 0), ("timeout", 300),
                          ("attempts", 2), ("calls", 6)):
        add.add_argument(f"--{name}", type=int, default=default)
    args = parser.parse_args()
    if args.command == "diagnostic":
        print(json.dumps(diagnostic()))
        return
    if args.command == "check-isolation":
        check_isolation()
        return
    setup()
    (RUN / "host").mkdir(exist_ok=True)
    if args.command == "browser-service":
        supervise_browser()
        return
    if args.command == "check-profile-idle":
        check_profile_idle()
        return
    if args.command == "activate-browser":
        activate_browser()
        return
    db.migrate()
    if args.command == "worker":
        if args.daily_runs < 1 or args.daily_tokens < 1:
            raise ValueError("Daily budgets must be positive")
        scheduler.worker(args.daily_runs, args.daily_tokens)
    elif args.command == "status":
        print(json.dumps(status(), indent=2))
    elif args.command == "backup":
        print(host_backup.backup(args.destination, args.keep, args.bytes))
    elif args.command == "verify-backup":
        host_backup.validate(args.folder)
        print("PASS backup checksum and SQLite integrity")
    else:
        result = queue(args)
        if result is not None:
            print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, sqlite3.Error, psutil.Error, subprocess.SubprocessError) as exc:
        sys.exit(f"BLOCKED {exc}")
