import shutil
import sys

import tomlkit

from .local import ROOT, RUN, atomic, lock

SETTINGS = ROOT / ".codex/config.toml"
SERVER = "ecommerce_ops_chrome"


def configure():
    SETTINGS.parent.mkdir(exist_ok=True)
    desired = {"command": sys.executable, "args": ["-m", "ecommerce_ops.mcp"],
               "cwd": str(ROOT)}
    with lock("configuration"):
        document = tomlkit.parse(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else tomlkit.document()
        servers = document.setdefault("mcp_servers", tomlkit.table())
        current = servers.get(SERVER, {})
        if current and current.get("args") != desired["args"]:
            raise ValueError(f"Existing {SERVER} entry belongs to another launcher")
        if current and any(key in current for key in ("url", "bearer_token_env_var")):
            raise ValueError(f"Existing {SERVER} entry is not a stdio launcher")
        if all(current.get(key) == value for key, value in desired.items()):
            return
        if SETTINGS.exists():
            shutil.copy2(SETTINGS, RUN / "backups/codex-config.toml")
        servers[SERVER] = {**current, **desired}
        atomic(SETTINGS, tomlkit.dumps(document))


def rollback():
    with lock("configuration"):
        backup = RUN / "backups/codex-config.toml"
        if not backup.is_file():
            raise RuntimeError("No previous project configuration backup")
        atomic(SETTINGS, backup.read_text(encoding="utf-8"))
