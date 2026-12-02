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


CAPABILITIES = frozenset("""
account store product inventory pricing order customer-service marketing advertising analytics
content livestream affiliate inquiry rfq quotation lead logistics settlement
""".split())
STATES = {"NOT_IMPLEMENTED", "DOCUMENTED", "NEEDS_LOGIN", "VERIFIED_READ", "VERIFIED_WRITE", "BLOCKED", "UNKNOWN"}


def catalog():
    import json

    rows = json.loads((ROOT / "platforms/registry.json").read_text(encoding="utf-8"))["platforms"]
    return rows


def discover(query):
    normalized = query.strip().casefold()
    matches = [row for row in catalog() if normalized in
               {label.casefold() for label in [row["id"], row["name"], *row["aliases"]]}]
    if len(matches) != 1:
        raise ValueError("Use an exact platform ID, name or registered alias")
    return matches[0]


def manifest(query):
    from .business import platform_evidence

    platform = discover(query)
    rows = platform_evidence(platform["id"])
    return platform | {"catalogued": True, "default_capabilities": dict.fromkeys(sorted(CAPABILITIES), "UNKNOWN"),
                       "scoped_observations": rows}
