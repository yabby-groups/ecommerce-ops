import argparse
import json
import os
import platform
import shutil
import sqlite3
import subprocess
import sys

import psutil

from . import browser, browser_migration, business_cli, configuration, db, operations_cli
from .local import ROOT, RUN, atomic, now, save, setup


def doctor(start=False, configure=False):
    results = {}

    def check(name, operation):
        try:
            results[name] = {"state": "PASS", "evidence": operation()}
        except (OSError, RuntimeError, ValueError, psutil.Error, sqlite3.Error) as exc:
            results[name] = {"state": "BLOCKED", "evidence": str(exc)}

    checks = {name: shutil.which(name) for name in ("git", "uv", "python3", "node", "npm", "npx", "codex")}
    environment = {"os": platform.platform(), "architecture": platform.machine(),
                   "python": sys.version.split()[0], "shell": os.getenv("SHELL") or os.getenv("COMSPEC"),
                   "uid": os.getuid() if hasattr(os, "getuid") else None,
                   "display": bool(os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")),
                   "free_bytes": shutil.disk_usage(ROOT).free, "detected": checks}
    check("environment", lambda: environment)
    check("database", db.migrate)
    check("chrome", lambda: str(browser.chrome_path()))
    if configure:
        check("project_config", configuration.configure)
    check("browser", lambda: browser.start() if start else browser.status("default"))
    if results["browser"]["state"] == "PASS":
        results["environment"]["evidence"]["display"] = True

    def configured():
        if not checks["codex"]:
            raise RuntimeError("Codex CLI not found")
        process = subprocess.run([checks["codex"], "mcp", "get", configuration.SERVER],
                                 cwd=ROOT, capture_output=True, text=True, timeout=15)
        expected = str(ROOT / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"))
        if process.returncode or expected not in process.stdout:
            raise RuntimeError("Project MCP is not visible in CLI. Check project trust and config inheritance.")
        return "Resolved project launcher in Codex CLI"

    check("codex_config_resolution", configured)
    results["codex_live_mcp"] = {"state": "UNKNOWN", "evidence": "Invoke list_pages in the current Codex session"}
    results["human_shared_session"] = {"state": "UNKNOWN", "evidence": "Follow docs/acceptance.md"}
    report = {"time": now(), "checks": results}
    save(RUN / "logs/init.json", report)
    lines = ["# Initialization", "", report["time"], ""]
    lines.extend(f"- **{name}** {data['state']}" for name, data in results.items())
    atomic(RUN / "logs/init.md", "\n".join(lines) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(prog="ecommerce-ops")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "upgrade", "doctor", "status", "clean", "rollback-config"):
        command = commands.add_parser(name)
        if name in {"init", "upgrade"}:
            command.add_argument("--no-browser", action="store_true")
    browser_migration.configure(commands.add_parser("browser"))
    stores = commands.add_parser("store").add_subparsers(dest="action", required=True)
    stores.add_parser("list")
    register = stores.add_parser("register")
    for field in ("id", "platform", "external_id", "profile", "currency", "timezone"):
        register.add_argument(field)
    tasks = commands.add_parser("task").add_subparsers(dest="action", required=True)
    tasks.add_parser("list")
    tasks.add_parser("resume").add_argument("id")
    add = tasks.add_parser("add")
    for field in ("id", "store", "target", "operation", "impact"):
        add.add_argument(field)
    add.add_argument("level", type=int, choices=range(4))
    bind = tasks.add_parser("bind")
    for field in ("id", "profile", "target"):
        bind.add_argument(field)
    for name in ("backup", "restore", "export", "import"):
        command = commands.add_parser(name)
        command.add_argument("filename")
        if name in {"restore", "import"}:
            command.add_argument("--confirm", required=True, choices=["replace-business-data"])
    reset = commands.add_parser("reset")
    reset.add_argument("scope", choices=("environment", "business"))
    reset.add_argument("--confirm", required=True, choices=["environment", "business"])
    business_cli.configure(commands)
    operations_cli.configure(commands)
    args = parser.parse_args()
    setup()
    result = None
    if args.command in {"init", "upgrade", "doctor", "status"}:
        initialize = args.command in {"init", "upgrade"}
        result = doctor(initialize and not args.no_browser, initialize)
    elif args.command in {"agent", "team"}:
        result = operations_cli.run(args)
    elif args.command == "business":
        result = business_cli.run(args)
    elif args.command == "browser":
        if args.action in {"discover", "migrate", "login-check"}:
            result = browser_migration.run(args)
        elif args.action in {"backup", "restore"}:
            from . import browser_backup

            result = browser_backup.transfer(args.profile, getattr(args, "snapshot", None))
        elif args.action in {"pause", "resume"}:
            browser.handoff(args.profile, args.action == "pause")
        elif args.action == "restart":
            browser.stop(args.profile)
            result = browser.start(args.profile)
        else:
            result = getattr(browser, args.action)(args.profile)
    elif args.command in {"store", "task"}:
        db.migrate()
        if args.action == "register":
            db.register_store(args.id, args.platform, args.external_id, args.profile, args.currency, args.timezone)
        elif args.action == "add":
            db.add_task(args.id, args.store, args.target, args.operation, args.impact, args.level)
        elif args.action == "bind":
            db.bind_tab(args.id, args.profile, args.target)
        elif args.action == "resume":
            result = db.resume(args.id)
        else:
            table = {"store": "stores", "task": "operation_tasks"}[args.command]
            with db.connect() as connection:
                result = [dict(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY id")]
    elif args.command in {"backup", "restore", "export", "import"}:
        db.transfer(args.filename, restore=args.command in {"restore", "import"})
        db.migrate()
    elif args.command == "rollback-config":
        configuration.rollback()
    elif args.command == "clean":
        shutil.rmtree(RUN / "cache")
        (RUN / "cache").mkdir()
    elif args.command == "reset":
        if args.scope != args.confirm:
            raise ValueError("Confirmation must match reset scope")
        if args.scope == "business":
            from .local import lock
            with lock("database"), db.connect() as connection:
                tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
                connection.execute("PRAGMA defer_foreign_keys=ON")
                for table in tables:
                    if table not in {"schema_migrations", "browser_profiles"}:
                        identifier = table.replace('"', '""')
                        connection.execute(f'DELETE FROM "{identifier}"')
        else:
            for directory in (ROOT / "node_modules", RUN / "cache"):
                if directory.exists():
                    shutil.rmtree(directory)
            (RUN / "tools/npm-lock").unlink(missing_ok=True)
    if result is not None:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and "checks" in result:
            return 2 if any(row["state"] == "BLOCKED" for row in result["checks"].values()) else 0
        if isinstance(result, dict) and result.get("state") == "BLOCKED":
            return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, sqlite3.Error, psutil.Error, subprocess.SubprocessError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        sys.exit(2)
