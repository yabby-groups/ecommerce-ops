"""Local, integrity-checked business backups with bounded retention."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from . import db
from .local import ROOT, RUN, lock, save

SOURCES = ("workspace", "knowledge", "platforms/local")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(folder):
    return {path.relative_to(folder).as_posix(): digest(path)
            for path in sorted(folder.rglob("*")) if path.is_file() and path.name != "manifest.json"}


def validate(folder):
    expected = json.loads((folder / "manifest.json").read_text())
    if expected != manifest(folder) or "business.sqlite3" not in expected:
        raise ValueError("Backup checksum mismatch")
    with db.connect(folder / "business.sqlite3") as connection:
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Backup database failed integrity check")


def copy_business(source, destination):
    for relative in SOURCES:
        origin = source / relative
        if not origin.is_dir():
            continue
        if origin.is_symlink():
            raise ValueError(f"Business root is a symlink: {relative}")
        for entry in origin.rglob("*"):
            if entry.is_file() and not entry.is_symlink():
                target = destination / entry.relative_to(source)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(entry, target)


def backup(destination, keep, limit):
    destination = Path(destination).resolve()
    if keep < 1 or limit < 1:
        raise ValueError("Backup retention must be positive")
    if any(destination.is_relative_to(ROOT / relative) for relative in SOURCES):
        raise ValueError("Backup destination must be outside business source trees")
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    name = datetime.now(timezone.utc).strftime("business-%Y%m%dT%H%M%S%fZ")
    snapshot = name + ".sqlite3"
    with lock("host-backup"), tempfile.TemporaryDirectory(dir=destination) as temporary:
        temp = Path(temporary)
        folder = temp / name
        folder.mkdir(mode=0o700)
        # Avoid exhausting the project or backup volume with an obviously oversized copy.
        estimate = db.DATABASE.stat().st_size + sum(
            path.stat().st_size for relative in SOURCES for path in (ROOT / relative).rglob("*")
            if path.is_file() and not path.is_symlink()
        )
        if estimate > limit or shutil.disk_usage(destination).free < estimate:
            raise ValueError("Insufficient backup space or configured size limit")
        db.transfer(snapshot)
        try:
            shutil.copy2(RUN / "backups" / snapshot, folder / "business.sqlite3")
        finally:
            (RUN / "backups" / snapshot).unlink()
        copy_business(ROOT, folder)
        save(folder / "manifest.json", manifest(folder))
        validate(folder)
        size = lambda tree: sum(path.stat().st_size for path in tree.rglob("*") if path.is_file())
        total = size(folder)
        if total > limit:
            raise ValueError("Backup exceeds configured space limit")
        final = destination / name
        folder.rename(final)
        for index, old in enumerate(sorted(destination.glob("business-*"), reverse=True)):
            if old == final or old.is_symlink() or not (old / "manifest.json").is_file():
                continue
            total += size(old)
            if index >= keep or total > limit:
                shutil.rmtree(old)
        return str(final)
