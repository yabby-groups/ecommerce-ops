"""Offline snapshots of an individual Chrome profile under the project browser lock."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid

import psutil

from . import browser
from .browser_migration import system
from .host_backup import digest
from .local import RUN, lock, now, save


def profile_manifest(folder):
    return {path.relative_to(folder).as_posix(): digest(path)
            for path in sorted(folder.rglob("*")) if path.is_file()}


def copy_profile(source, target):
    excluded = {"SingletonLock", "SingletonSocket", "SingletonCookie", "DevToolsActivePort"}
    for path in source.rglob("*"):
        relative = path.relative_to(source)
        if relative.parts[0] in excluded:
            continue
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unsupported entry in Chrome profile: {relative}")
        destination = target / relative
        if path.is_dir():
            destination.mkdir(mode=0o700, parents=True, exist_ok=True)
        else:
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
            destination.chmod(0o600)


def transfer(name, snapshot=None):
    profile, _ = browser.paths(name)
    backups = RUN / "browser" / "backups"
    backups.mkdir(mode=0o700, exist_ok=True)
    with lock(f"browser-{name}"):
        if any(browser.uses_profile(p, profile) for p in psutil.process_iter()):
            raise RuntimeError("Stop Chrome and its supervising service before transferring the profile")
        if snapshot is None:
            if not profile.is_dir():
                raise ValueError("Chrome profile is missing")
            with tempfile.TemporaryDirectory(dir=backups) as temporary:
                staging = Path(temporary) / "snapshot"
                files = staging / "profile"
                files.mkdir(mode=0o700, parents=True)
                copy_profile(profile, files)
                save(staging / "snapshot.json", {"system": system(), "profile": name,
                                                 "time": now(), "files": profile_manifest(files)})
                destination = backups / f"{name}-{uuid.uuid4().hex}"
                staging.rename(destination)
            return {"backup": destination.name}
        if Path(snapshot).name != snapshot or not snapshot.startswith(f"{name}-"):
            raise ValueError("Use the backup name returned by browser backup")
        source = backups / snapshot
        metadata = json.loads((source / "snapshot.json").read_text(encoding="utf-8"))
        if metadata["system"] != system() or metadata["profile"] != name:
            raise ValueError("Snapshot system or profile mismatch")
        files = source / "profile"
        if not files.is_dir() or profile_manifest(files) != metadata["files"]:
            raise ValueError("Chrome profile backup checksum mismatch")
        # Stage a sibling so the replacement stays on the profile filesystem.
        with tempfile.TemporaryDirectory(dir=profile.parent) as temporary:
            staging = Path(temporary) / "profile"
            staging.mkdir(mode=0o700)
            copy_profile(files, staging)
            retained = profile.with_name(f"{name}.before-restore-{uuid.uuid4().hex}")
            if profile.exists():
                profile.rename(retained)
            try:
                os.replace(staging, profile)
            except OSError:
                if retained.exists():
                    retained.rename(profile)
                raise
        return {"profile": name, "retained": retained.name if retained.exists() else None}
