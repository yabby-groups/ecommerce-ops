import json
import os
from pathlib import Path
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".runtime"


def now():
    return datetime.now(timezone.utc).isoformat()


def setup():
    for name in ("tools", "bin", "cache", "temp", "browser/profiles", "database",
                 "downloads", "logs", "locks", "backups", "browser/imports",
                 "browser/migration-reports"):
        (RUN / name).mkdir(parents=True, exist_ok=True)
    for name in ("stores", "products", "assets", "reports", "tasks"):
        (ROOT / "workspace" / name).mkdir(parents=True, exist_ok=True)


def atomic(path, value):
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(value)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def save(path, value):
    atomic(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


@contextmanager
def lock(name, blocking=True):
    with (RUN / "locks" / name).open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK if blocking else msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        yield


def child_environment():
    env = dict(os.environ)
    for key in ("TMP", "TEMP", "TMPDIR"):
        env[key] = str(RUN / "temp")
    env["XDG_CACHE_HOME"] = str(RUN / "cache")
    env["CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECK"] = "1"
    return env
