"""Explicit migration workflows for the project's persistent Chrome."""
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

from . import browser, db
from .local import ROOT, RUN, atomic, lock, now, save

SYSTEMS = ("macos", "windows", "ubuntu-desktop", "ubuntu-server")
STATUSES = ("LOGGED_IN", "LOGIN_REQUIRED", "VERIFICATION_REQUIRED", "ACCESS_DENIED", "UNKNOWN")
WAITING = STATUSES[1:4]
SYNC_TYPES = ("bookmarks", "reading-list", "history", "tabs", "settings", "extensions", "passwords")
CATEGORIES = ("bookmarks", "tabs", "sites", "store-entries", "product-entries")
IMPORTS = RUN / "browser/imports"
REPORTS = RUN / "browser/migration-reports"


def system():
    if sys.platform == "darwin":
        return "macos"
    if os.name == "nt":
        return "windows"
    if sys.platform.startswith("linux") and platform.freedesktop_os_release().get("ID") == "ubuntu":
        mode = RUN / "host/mode"
        if mode.is_file():
            return "ubuntu-" + mode.read_text().strip()
        return "ubuntu-desktop" if os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY") else "ubuntu-server"
    return sys.platform


def chrome_directory():
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Google/Chrome"
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "Google/Chrome/User Data"
    return Path(os.environ.get("CHROME_CONFIG_HOME") or os.environ.get("XDG_CONFIG_HOME")
                or Path.home() / ".config") / "google-chrome"


def discover(profiles):
    result = {"system": system(), "profile_confirmation": "chrome://version",
              "project_profiles": sorted(path.name for path in (RUN / "browser/profiles").iterdir()
                                         if path.is_dir() and not path.is_symlink())}
    try:
        result["chrome"] = str(browser.chrome_path())
    except RuntimeError:
        result["chrome"] = None
    if profiles:
        root = chrome_directory()
        result["chrome_directory"] = str(root)
        result["profile_directories"] = sorted(path.name for path in root.iterdir()
                                               if re.fullmatch(r"Default|Profile [0-9]+", path.name)
                                               and path.is_dir() and not path.is_symlink()) if root.is_dir() else []
    return result


def clean_url(value):
    if not isinstance(value, str) or len(value) > 2048 or re.search(r"[\s\\\x00-\x1f\x7f]", value):
        raise ValueError("Expected a plain HTTP(S) URL")
    parts = urlsplit(value)
    if (parts.scheme not in ("http", "https") or not parts.hostname
            or not re.fullmatch(r"[a-zA-Z0-9.-]+", parts.hostname)
            or parts.username is not None or parts.password is not None or "?" in value or "#" in value):
        raise ValueError("Use HTTP(S) URLs without credentials, query or fragment")
    port = parts.port
    host = parts.hostname
    if port and (parts.scheme, port) not in {("https", 443), ("http", 80)}:
        host += f":{port}"
    return urlunsplit((parts.scheme, host, parts.path or "/", "", ""))


def label(value):
    if not isinstance(value, str) or len(value) > 256 or any(ord(char) < 32 for char in value):
        raise ValueError("Expected non-sensitive plain text up to 256 characters")
    return value.strip()


class BookmarkExport(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.levels = []
        self.folder = ""
        self.tag = None

    def handle_starttag(self, tag, attrs):
        if tag == "dl":
            if len(self.levels) >= 64:
                raise ValueError("Bookmark folder nesting exceeds 64 levels")
            self.levels.append(self.folder)
            self.folder = ""
        if tag in {"a", "h3"}:
            self.tag = tag
            self.title = ""
            self.url = dict(attrs).get("href")

    def handle_data(self, data):
        if self.tag:
            self.title += data

    def handle_endtag(self, tag):
        if tag == self.tag:
            title = label(" ".join(self.title.split()))
            if tag == "h3":
                self.folder = title
            else:
                self.rows.append((tuple(filter(None, self.levels)), title, self.url))
            self.tag = None
        if tag == "dl" and self.levels:
            self.levels.pop()


def input_text(name, suffix):
    if Path(name).name != name or not name.endswith(suffix):
        raise ValueError(f"Use a {suffix} filename in .runtime/browser/imports")
    path = IMPORTS / name
    if IMPORTS.is_symlink() or path.is_symlink() or not path.is_file() or path.stat().st_size > 10_000_000:
        raise ValueError("Use a regular import file under 10 MB")
    return path.read_text(encoding="utf-8-sig")


def read_import(args):
    rows = []
    rejected = 0
    checklist = {}
    if args.bookmarks:
        parser = BookmarkExport()
        source = input_text(args.bookmarks, ".html")
        if "NETSCAPE-Bookmark-file-1" not in source[:1024]:
            raise ValueError("Expected a Chrome bookmark export")
        parser.feed(source)
        parser.close()
        for folders, title, url in parser.rows:
            try:
                rows.append((("bookmarks", *folders), title, clean_url(url)))
            except ValueError:
                rejected += 1
    if args.tabs:
        for line in input_text(args.tabs, ".txt").splitlines():
            if line.strip():
                rows.append((("tabs",), "", clean_url(line.strip())))
    if args.manifest:
        data = json.loads(input_text(args.manifest, ".json"))
        if not isinstance(data, dict) or data.keys() - {*CATEGORIES, "extensions", "settings"}:
            raise ValueError("Unknown migration manifest fields")
        for category in CATEGORIES:
            for item in data.get(category, []):
                if set(item) - {"url", "title", "category"}:
                    raise ValueError("Unknown website fields")
                folder = label(item.get("category", ""))
                rows.append((tuple(filter(None, (category, folder))), label(item.get("title", "")),
                             clean_url(item["url"])))
        extensions = data.get("extensions", [])
        if not isinstance(extensions, list) or any(not isinstance(item, str) or not re.fullmatch(r"[a-p]{32}", item)
                                                   for item in extensions):
            raise ValueError("Extensions must be Chrome Web Store IDs")
        settings = data.get("settings", {})
        allowed = {"show-bookmarks-bar": {True, False}, "startup": {"new-tab", "restore-tabs"}}
        if not isinstance(settings, dict) or any(key not in allowed or value not in allowed[key]
                                                 for key, value in settings.items()):
            raise ValueError("Unsupported settings checklist")
        if "show-bookmarks-bar" in settings and type(settings["show-bookmarks-bar"]) is not bool:
            raise ValueError("show-bookmarks-bar requires a boolean")
        checklist = {"extensions": [{"id": item, "compatibility": "UNKNOWN"}
                                    for item in dict.fromkeys(extensions)], "settings": settings}
    return rows, rejected, checklist


def bookmark_urls(path):
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Target bookmark file must belong to the project Profile")
    if not path.exists():
        return set()
    roots = json.loads(path.read_text(encoding="utf-8"))["roots"]
    found = set()
    stack = list(roots.values())
    while stack:
        item = stack.pop()
        if item.get("type") == "url":
            try:
                found.add(clean_url(item["url"]))
            except ValueError:
                pass
        stack.extend(item.get("children", []))
    return found


def bookmark_html(rows, folder):
    tree = {"folders": {}, "links": []}
    for folders, title, url in rows:
        node = tree
        for name in folders:
            node = node["folders"].setdefault(name, {"folders": {}, "links": []})
        node["links"].append((title, url))

    def render(node):
        for title, url in node["links"]:
            yield f'<DT><A HREF="{escape(url, quote=True)}">{escape(title or url)}</A>'
        for name, child in node["folders"].items():
            yield f"<DT><H3>{escape(name)}</H3><DL><p>"
            yield from render(child)
            yield "</DL><p>"

    return "\n".join(("<!DOCTYPE NETSCAPE-Bookmark-file-1>", '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
                      "<TITLE>Bookmarks</TITLE><H1>Bookmarks</H1><DL><p>",
                      f"<DT><H3>{folder}</H3><DL><p>", *render(tree), "</DL><p></DL><p>", ""))


def report(profile, mode, **data):
    result = {"profile": profile, "mode": mode, "checked": now(), **data}
    path = REPORTS / f"{profile}-{mode}-{uuid4().hex}.json"
    save(path, result)
    return result | {"report": str(path.relative_to(ROOT))}


def target_path(profile, chrome_profile="Default"):
    root, _ = browser.paths(profile)
    if root.resolve() != root or not root.is_dir():
        raise ValueError("Start the selected project Profile first")
    if not re.fullmatch(r"Default|Profile [0-9]+", chrome_profile):
        raise ValueError("Use the Chrome Profile directory name from chrome://version")
    target = root / chrome_profile
    if target.is_symlink() or not target.is_dir():
        raise ValueError("Chrome Profile directory was not found under the project Profile")
    return target


def import_data(args):
    if not any((args.bookmarks, args.tabs, args.manifest)):
        raise ValueError("Select at least one import file")
    rows, rejected, checklist = read_import(args)
    with lock(f"browser-{args.profile}"):
        target = target_path(args.profile, args.chrome_profile)
        active = browser.endpoint(args.profile)
        seen = bookmark_urls(target / "Bookmarks")
        additions = []
        for row in rows:
            if row[2] not in seen:
                additions.append(row)
                seen.add(row[2])
        digest = hashlib.sha256(json.dumps([str(target), active, additions, checklist, rejected],
                                          ensure_ascii=False).encode()).hexdigest()
        result = dict(target=str(target), additions=additions, duplicates=len(rows) - len(additions),
                      excluded=rejected, checklist=checklist, preview=digest)
        if args.confirm:
            if args.confirm != digest or not browser.paused(args.profile):
                raise ValueError("Pause the Profile and confirm the current preview fingerprint")
            folder = "Ecommerce Ops Migration " + digest[:16]
            if additions:
                destination = IMPORTS / f"ready-{digest[:16]}.html"
                atomic(destination, bookmark_html(additions, folder))
                result.update(bookmark_file=str(destination.relative_to(ROOT)), rollback_folder=folder)
            result["state"] = "WAITING_FOR_HUMAN" if additions or any(checklist.values()) else "NO_CHANGES"
        else:
            result["state"] = "PREVIEW"
        return report(args.profile, "import", **result)


def sync(args):
    with lock(f"browser-{args.profile}"):
        target = target_path(args.profile, args.chrome_profile)
        _, version = browser.endpoint(args.profile)
        if not browser.paused(args.profile):
            raise ValueError("Pause the project Profile before starting sync")
        return report(args.profile, "sync", state="WAITING_FOR_HUMAN", target=str(target), chrome=version,
                      categories=args.category, settings_url="chrome://settings/syncSetup",
                      existing_bookmark_urls=len(bookmark_urls(target / "Bookmarks")),
                      sync_status="UNKNOWN", shop_sessions="UNKNOWN")


def login_check(args):
    db.migrate()
    if args.store:
        if not args.entry:
            raise ValueError("Use --entry with the approved platform URL")
        inspecting = not any((args.state, args.tab, args.observed, args.permission))
        if not inspecting and not all((args.state, args.tab, args.observed)):
            raise ValueError("Recording requires entry, observed state, tab and --observed")
        if args.permission and args.state != "LOGGED_IN":
            raise ValueError("Record permissions only after verifying access")
        entry = clean_url(args.entry)
        if not entry.startswith("https://"):
            raise ValueError("Store entry must use HTTPS")
        with lock(f"browser-{args.profile}"), db.connect() as connection:
            store = connection.execute("SELECT * FROM stores WHERE id=? AND profile=?",
                                       (args.store, args.profile)).fetchone()
            if not store:
                raise ValueError("Register the store on the selected project Profile")
            from .scheduler import registered_page

            registered_page(store, args.entry)
            endpoint, _ = browser.endpoint(args.profile)
            with browser.HTTP.open(endpoint + "/json/list", timeout=3) as response:
                pages = json.load(response)
            if inspecting:
                return {"profile": args.profile, "store": args.store, "entry": args.entry,
                        "tabs": [page["id"] for page in pages if page["type"] == "page"
                                 and page["url"] == args.entry]}
            page = next((page for page in pages if page["id"] == args.tab and page["type"] == "page"), None)
            if not page or urlsplit(page["url"]).scheme != "https":
                raise ValueError("The observed HTTPS tab is absent from this project Chrome")
            if args.state == "LOGGED_IN" and urlsplit(page["url"]).hostname != urlsplit(entry).hostname:
                raise ValueError("Verify the authenticated shop on the registered entry host")
            connection.execute("""
                INSERT INTO browser_login_checks VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(store_id, profile) DO UPDATE SET entry=excluded.entry, state=excluded.state,
                checked=excluded.checked, permissions=excluded.permissions, tab=excluded.tab
                """, (args.store, args.profile, args.entry, args.state, now(),
                      json.dumps([label(item) for item in args.permission]), args.tab))
    elif args.entry or args.state or args.tab or args.observed or args.permission:
        raise ValueError("Specify --store to record an observation")
    with db.connect() as connection:
        rows = connection.execute("""
            SELECT s.id AS store, s.platform, s.profile, c.entry, COALESCE(c.state, 'UNKNOWN') AS state,
                   c.checked, c.permissions FROM stores s LEFT JOIN browser_login_checks c
            ON s.id=c.store_id AND s.profile=c.profile WHERE s.profile=? ORDER BY s.id
            """, (args.profile,)).fetchall()
    records = [dict(row) | {"permissions": json.loads(row["permissions"] or "[]"),
                            "needs_login": row["state"] == "LOGIN_REQUIRED",
                            "device_verification": row["state"] == "VERIFICATION_REQUIRED",
                            "needs_reauthorization": row["state"] == "ACCESS_DENIED"}
               for row in rows]
    return report(args.profile, "login-check", stores=records,
                  waiting_for_human=[item for item in records if item["state"] in WAITING],
                  workflow_state="WAITING_FOR_HUMAN" if any(item["state"] in WAITING for item in records) else "UNKNOWN")


def configure(command):
    actions = command.add_subparsers(dest="action", required=True)
    for name in ("start", "status", "hide", "show", "pause", "takeover", "resume", "stop",
                 "restart", "connect", "doctor", "backup", "restore"):
        action = actions.add_parser(name)
        action.add_argument("--profile", default="default")
        if name == "restore":
            action.add_argument("snapshot")
            action.add_argument("--confirm", required=True, choices=["replace-profile"])
    agent = actions.add_parser("agent")
    agent.add_argument("--profile", default="default")
    agent.add_argument("--session", required=True)
    from argparse import REMAINDER

    agent.add_argument("page_command", nargs=REMAINDER)
    actions.add_parser("discover").add_argument("--profiles", action="store_true")
    login = actions.add_parser("login-check")
    login.add_argument("--profile", default="default")
    login.add_argument("--store")
    login.add_argument("--entry")
    login.add_argument("--state", choices=STATUSES)
    login.add_argument("--tab")
    login.add_argument("--observed", action="store_true")
    login.add_argument("--permission", action="append", default=[])
    modes = actions.add_parser("migrate").add_subparsers(dest="mode", required=True)
    for name in ("plan", "attach", "sync", "import", "status"):
        mode = modes.add_parser(name)
        mode.add_argument("--profile", default="default")
        if name in {"import", "sync"}:
            mode.add_argument("--chrome-profile", default="Default")
        if name == "plan":
            mode.add_argument("--source", choices=SYSTEMS, required=True)
            mode.add_argument("--mode", dest="selected", choices=("attach", "sync", "import"), required=True)
        if name == "attach":
            mode.add_argument("--pid", type=int)
            mode.add_argument("--url", action="append", default=[])
            mode.add_argument("--authorize", action="store_true")
            mode.add_argument("--detach", action="store_true")
        if name == "sync":
            mode.add_argument("--category", action="append", choices=SYNC_TYPES, required=True)
        if name == "import":
            mode.add_argument("--bookmarks")
            mode.add_argument("--tabs")
            mode.add_argument("--manifest")
            mode.add_argument("--confirm")


def run(args):
    if args.action == "discover":
        return discover(args.profiles)
    browser.paths(args.profile)
    if args.action == "login-check":
        return login_check(args)
    if args.mode == "status":
        return [json.loads(path.read_text(encoding="utf-8")) for path in
                sorted(REPORTS.glob(f"{args.profile}-*.json"), key=lambda path: path.stat().st_mtime)]
    if args.mode == "plan":
        root, _ = browser.paths(args.profile)
        if args.selected == "attach" and args.source != system():
            raise ValueError("Attach runs on the same host as the existing Chrome")
        return report(args.profile, "plan", state="PREVIEW", source=args.source, target_system=system(),
                      selected=args.selected, project_target=str(root), project_target_exists=root.is_dir(),
                      categories={"attach": ["approved open tabs"], "import": CATEGORIES + ("settings", "extensions"),
                                  "sync": SYNC_TYPES}[args.selected], shop_sessions="UNKNOWN")
    if args.mode == "attach":
        from .browser_attach import attach
        return attach(args)
    if args.mode == "sync":
        return sync(args)
    return import_data(args)
