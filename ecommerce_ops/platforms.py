import re
import tomllib
from urllib.parse import urlsplit

from .local import ROOT


def load(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", name):
        raise ValueError("Invalid platform name")
    with (ROOT / "platforms/local" / f"{name}.toml").open("rb") as stream:
        data = tomllib.load(stream)
    if data["id"] != name:
        raise ValueError("Platform ID does not match filename")
    host = urlsplit(data["entry"])
    if host.scheme != "https" or not host.hostname or host.username or host.password:
        raise ValueError("Platform entry must use HTTPS without inline credentials")
    for state in data["capabilities"].values():
        if state not in {"UNKNOWN", "PASS", "FAIL", "BLOCKED"}:
            raise ValueError("Unknown capability status")
    return data
