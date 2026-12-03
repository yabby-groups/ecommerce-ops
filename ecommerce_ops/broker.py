"""Project browser broker. Only the dispatcher accesses the official MCP."""
import argparse
from concurrent.futures import Future
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from queue import Empty, Full, PriorityQueue
import re
import secrets
import sys
import threading
import time
from urllib.request import Request

import psutil

from . import browser
from .broker_backend import Backend
from .local import ROOT, RUN, lock, now, save, setup

TTL = 45
ADMIN = {"pause", "resume", "takeover", "release", "grant", "shutdown", "inventory"}
TOOLS = {
    "list_pages": (),
    "new_page": (),
    "select_page": ("pageId",),
    "take_snapshot": ("pageId",),
    "take_screenshot": ("pageId",),
    "navigate_page": ("pageId",),
    "click": ("pageId", "uid"),
    "fill": ("pageId", "uid", "value"),
    "close_page": ("pageId",),
}
FIXTURE = ROOT / "tests/fixture.html"


def token():
    return secrets.token_urlsafe(24)


def record(profile, admin=False):
    browser.paths(profile)
    return RUN / "browser" / f"{profile}.broker{'-admin' if admin else ''}.json"


def rpc(profile, action, session=None, **data):
    info = json.loads(record(profile, action in ADMIN).read_text())
    request = Request(f"http://127.0.0.1:{int(info['port'])}/rpc",
                      json.dumps({"action": action, "session": session} | data).encode(),
                      {"Authorization": "Bearer " + info["key"], "Content-Type": "application/json"})
    with browser.HTTP.open(request, timeout=60) as response:
        reply = json.load(response)
    if "error" in reply:
        raise ValueError(reply["error"])
    return reply["result"]


@dataclass
class Client:
    name: str
    client_id: str = field(default_factory=token)
    expires: float = field(default_factory=lambda: time.monotonic() + TTL)
    selected: str | None = None
    task: str | None = None
    target: str | None = None
    store: str | None = None
    calls: int = 0


@dataclass
class Page:
    target: str
    url: str
    owner: str | None
    fixture: bool
    state: str = "AGENT_OWNED"
    uids: dict = field(default_factory=dict)
    store: str | None = None
    expires: float | None = None
    marker: str | None = None
    task: str | None = None


class Broker:
    def __init__(self, profile, server):
        self.profile = profile
        self.server = server
        self.clients = {}
        self.pages = {}
        self.backend = None
        self.instance = None
        self.generation = token()
        self.started = time.monotonic()
        self.inflight = None
        self.lock = threading.Lock()
        self.queue = PriorityQueue(maxsize=64)
        self.sequence = 0
        self.draining = set()
        self.stopping = False

    def invalidate(self):
        self.pages.clear()
        self.generation = token()
        if self.backend:
            self.backend.close()
            self.backend = None

    def submit(self, data):
        action = data["action"]
        if action == "status":
            with self.lock:
                return self.status()
        future = Future()
        with self.lock:
            self.sequence += 1
            priority = 0 if action in {"pause", "resume", "takeover", "release", "shutdown"} else 1
            drain = "*" if action in {"pause", "shutdown"} else data.get("page") if action == "takeover" else None
            if priority == 0 and drain:
                self.draining.add(drain)
            try:
                self.queue.put_nowait((priority, self.sequence, data, future, time.monotonic(), drain))
            except Full:
                if drain:
                    self.draining.discard(drain)
                raise ValueError("Browser queue is full") from None
        return future.result(timeout=50)

    def dispatch(self):
        while not self.stopping:
            try:
                _, _, data, future, queued, drain = self.queue.get(timeout=1)
            except Empty:
                self.reap()
                continue
            start = time.monotonic()
            self.inflight = data["action"]
            outcome = "PASS"
            try:
                self.reap()
                if start - queued > 15:
                    raise ValueError("Browser operation expired in queue")
                future.set_result(self.execute(data))
            except (OSError, RuntimeError, ValueError, KeyError, TypeError, psutil.Error) as exc:
                outcome = "BLOCKED" if isinstance(exc, ValueError) else "FAIL"
                if outcome == "FAIL":
                    self.invalidate()
                future.set_exception(ValueError(str(exc) if outcome == "BLOCKED" else
                                                "Broker operation failed. Page leases invalidated."))
            finally:
                with self.lock:
                    if drain:
                        self.draining.discard(drain)
                self.inflight = None
                if data["action"] not in {"heartbeat", "register"}:
                    with (RUN / "logs" / f"broker-{self.profile}.jsonl").open("a", encoding="utf-8") as log:
                        log.write(json.dumps({
                            "time": now(), "action": data["action"], "result": outcome,
                            "queue_ms": round(1000 * (start - queued)),
                            "duration_ms": round(1000 * (time.monotonic() - start)),
                        }) + "\n")

    def reap(self):
        for page in self.pages.values():
            if page.expires is not None and time.monotonic() >= page.expires:
                page.owner = None
                page.uids.clear()
                page.state = "REVALIDATING"
        expired = [key for key, client in self.clients.items() if client.expires < time.monotonic()]
        for key in expired:
            self.disconnect(key)

    def disconnect(self, key):
        self.clients.pop(key, None)
        for page in self.pages.values():
            if page.owner == key:
                page.owner = None
                page.state = "REVALIDATING"
                page.uids.clear()

    def status(self):
        return {
            "profile": self.profile, "pid": os.getpid(), "generation": self.generation,
            "chrome_pid": self.instance[1] if self.instance else None,
            "backend_pid": self.backend.child.pid if self.backend else None,
            "rss_bytes": psutil.Process().memory_info().rss,
            "uptime_seconds": round(time.monotonic() - self.started),
            "pending": self.queue.qsize(), "inflight": self.inflight,
            "paused": browser.paused(self.profile), "draining": sorted(self.draining),
            "clients": [{"client_id": client.client_id, "agent_id": client.name,
                         "selected_tab": client.selected, "task_id": client.task,
                         "lease_expires_in": round(client.expires - time.monotonic())}
                        for client in self.clients.copy().values()],
            "tabs": [{"pageId": key, "target": page.target, "state": page.state,
                      "owner": self.clients[page.owner].client_id if page.owner in self.clients else None}
                     for key, page in self.pages.copy().items()],
        }

    def refresh(self):
        try:
            url, _ = browser.endpoint(self.profile)
            state = browser.identity(self.profile)[2]
            with browser.HTTP.open(url + "/json/version", timeout=2) as response:
                websocket = json.load(response)["webSocketDebuggerUrl"]
            instance = (url, state["pid"], state["created"], websocket)
            if instance != self.instance or (self.backend and self.backend.child.poll() is not None):
                self.invalidate()
                self.instance = instance
            if not self.backend:
                mapping = RUN / "browser" / f"{self.profile}.{token()}.targets"
                self.backend = Backend(url, mapping, RUN / "logs" / f"broker-mcp-{self.profile}.log")
            with browser.HTTP.open(url + "/json/list", timeout=2) as response:
                tabs = {tab["id"]: tab["url"] for tab in json.load(response) if tab["type"] == "page"}
        except Exception:
            self.instance = None
            raise
        for key, page in list(self.pages.items()):
            if page.target not in tabs:
                del self.pages[key]
            elif tabs[page.target] != page.url:
                page.owner = None
                page.uids.clear()
                page.state = "BLOCKED"
        return tabs

    def execute(self, data):
        action = data["action"]
        key = data.get("session")
        if action == "register":
            if len(self.clients) >= 32:
                raise ValueError("Browser client limit reached")
            session = token()
            client = Client(str(data["name"])[:80])
            scope = data.get("scope")
            if scope:
                if (not isinstance(scope, dict) or not all(isinstance(scope.get(field), str)
                        for field in ("task", "store", "target")) or type(scope.get("calls")) is not int):
                    raise ValueError("Invalid scheduled scope")
                client.task = scope["task"]
                client.store = scope["store"]
                client.target = scope["target"]
                client.calls = min(40, int(scope["calls"]))
            self.clients[session] = client
            return {"session": session, "client_id": client.client_id}
        if action == "disconnect":
            self.disconnect(key)
            return {}
        if action in {"pause", "resume"}:
            browser.write_handoff(self.profile, action == "pause")
            for page in self.pages.values():
                page.uids.clear()
                page.owner = None
                page.state = "REVALIDATING"
            return {}
        if action == "shutdown":
            self.stopping = True
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return {}
        if action in {"grant", "inventory"}:
            with lock(f"browser-{self.profile}", blocking=False):
                tabs = self.refresh()
                if action == "inventory":
                    return [{"target": target, "url": url} for target, url in tabs.items()]
                return self.grant(data, tabs)
        if action in {"takeover", "release"}:
            page = self.pages.get(data["page"])
            if not page:
                raise ValueError("Unknown page lease")
            page.uids.clear()
            page.owner = None
            page.state = "HUMAN_OWNED" if action == "takeover" else "REVALIDATING"
            return {}
        client = self.clients.get(key)
        if client is None:
            raise ValueError("Browser session expired. Reconnect the adapter.")
        client.expires = time.monotonic() + TTL
        if action == "heartbeat":
            return {}
        if action != "call":
            raise ValueError("Unknown browser action")
        if browser.paused(self.profile) or "*" in self.draining:
            raise ValueError("Browser automation is paused")
        if os.getenv("ECOMMERCE_OPS_DESKTOP"):
            from .scheduler import desktop_session

            if not desktop_session("session-active"):
                raise ValueError("The graphical session is unavailable or locked")
        with lock(f"browser-{self.profile}", blocking=False):
            return self.call(key, client, data["tool"], data["arguments"])

    def grant(self, data, tabs):
        from . import db, scheduler

        if browser.paused(self.profile):
            raise ValueError("Resume browser automation before granting observation")
        target = data["target"]
        url = tabs.get(target)
        with db.connect() as connection:
            store = connection.execute("SELECT * FROM stores WHERE id=?", (data["store"],)).fetchone()
        if not store or store["profile"] != self.profile or not url:
            raise ValueError("Store or Chrome target unavailable")
        scheduler.registered_page(store, url)
        if any(page.target == target and page.state in {"AGENT_OWNED", "HUMAN_OWNED", "AVAILABLE"}
               for page in self.pages.values()):
            raise ValueError("Release the current owner before granting the page")
        marker = data.get("marker")
        if not isinstance(marker, str) or not marker.strip():
            raise ValueError("Supply the exact visible store identity text")
        owner = None
        task = data.get("task")
        if bool(data.get("client")) == bool(task):
            raise ValueError("Specify one active client or scheduled task")
        if task:
            with db.connect() as connection:
                scheduled = connection.execute("""SELECT s.page_url, o.store_id FROM scheduled_tasks s
                    JOIN operation_tasks o ON o.id=s.id WHERE s.id=?""", (task,)).fetchone()
            if not scheduled or scheduled["page_url"] != url or scheduled["store_id"] != store["id"]:
                raise ValueError("Scheduled task does not match the authorized store page")
        if data.get("client"):
            owner = next((key for key, client in self.clients.items()
                          if client.client_id == data["client"] and client.task is None), None)
            if owner is None:
                raise ValueError("Interactive client unavailable")
        page_id = token()
        self.pages[page_id] = Page(target, url, owner, False,
                                   "AGENT_OWNED" if owner else "AVAILABLE",
                                   store=store["id"], expires=time.monotonic() + 120, marker=marker, task=task)
        return {"pageId": page_id}

    def call(self, key, client, tool, arguments):
        if (tool not in TOOLS or not isinstance(arguments, dict)
                or set(arguments) != set(TOOLS[tool])
                or not all(isinstance(value, str) for value in arguments.values())):
            raise ValueError("Unsupported browser tool or arguments")
        tabs = self.refresh()
        if client.task:
            from . import db

            with db.connect() as connection:
                row = connection.execute("""SELECT state,lease_until FROM scheduled_tasks WHERE id=?""",
                                         (client.task,)).fetchone()
            if not row or row["state"] != "RUNNING" or (row["lease_until"] or 0) <= time.time():
                raise ValueError("Scheduled task no longer owns an active attempt")
            if client.calls <= 0 or tool not in {"list_pages", "take_snapshot"}:
                raise ValueError("Scheduled observation scope or call budget exceeded")
            client.calls -= 1
            for page in self.pages.values():
                if (page.target == client.target and page.store == client.store and page.task == client.task
                        and page.state == "AVAILABLE"):
                    page.state = "AGENT_OWNED"
                    page.owner = key
        if tool == "list_pages":
            pages = [{"id": page_id, "url": page.url, "selected": client.selected == page_id}
                     for page_id, page in self.pages.items()
                     if page.owner == key and page.state == "AGENT_OWNED"]
            return result(json.dumps({"pages": pages}), pages=pages)
        if tool == "new_page":
            if not self.server.fixtures:
                raise ValueError("Local acceptance mode is disabled")
            if len(self.pages) >= 64 or sum(page.owner == key for page in self.pages.values()) >= 8:
                raise ValueError("Browser page limit reached")
            page_id = token()
            url = f"http://127.0.0.1:{self.server.server_port}/fixture/{page_id}"
            self.backend.call("new_page", url=url, background=True, timeout=5000)
            matches = [entry for target, entry in self.backend.pages().items()
                       if entry["url"] == url and target not in tabs]
            if len(matches) != 1:
                raise RuntimeError("Could not verify newly created target")
            self.pages[page_id] = Page(matches[0]["target"], url, key, True)
            client.selected = page_id
            return result(f"Opened page {page_id}", pageId=page_id, url=url)
        page_id = arguments["pageId"]
        page = self.pages.get(page_id)
        if (not page or page.owner != key or page.state != "AGENT_OWNED"
                or page_id in self.draining):
            raise ValueError("Page lease unavailable")
        if tool == "select_page":
            client.selected = page_id
            return result(f"Selected page {page_id}")
        if not page.fixture and tool != "take_snapshot":
            raise ValueError("Page permits scoped observation only")
        entry = self.backend.pages().get(page.target)
        if not entry or entry["url"] != page.url or tabs.get(page.target) != page.url:
            raise RuntimeError("Page binding changed")
        params = {"pageId": entry["id"]}
        if tool in {"click", "fill"}:
            uid = page.uids.get(arguments["uid"])
            if not uid:
                raise ValueError("Element handle expired or belongs to another page")
            params["uid"] = uid
            if tool == "fill":
                params["value"] = arguments["value"]
        if tool == "navigate_page":
            params |= {"type": "reload", "timeout": 5000}
        page.uids.clear()
        guard = self.backend.mapping.with_suffix(".guard")
        save(guard, entry)
        generation = self.generation
        try:
            reply = self.backend.call(tool, **params)
        finally:
            guard.unlink(missing_ok=True)
        if tool == "close_page":
            del self.pages[page_id]
            return result("Page closed")
        if self.refresh().get(page.target) != page.url or self.generation != generation:
            raise ValueError("Page changed during operation. Lease revoked.")
        if tool == "take_snapshot":
            snapshot = "\n".join(block["text"] for block in reply["content"] if block["type"] == "text")

            if not page.fixture and not any(
                    re.match(r'^\s*uid=\S+ (?:StaticText|heading) "' +
                             re.escape(page.marker) + r'"(?:\s|$)', line)
                    for line in snapshot.splitlines()):
                page.owner = None
                page.state = "BLOCKED"
                raise ValueError("Visible store identity unavailable. Operator verification required.")

            def replace(match):
                handle = token()
                if page.fixture:
                    page.uids[handle] = match[2]
                return f"{match[1]}uid={handle}"

            snapshot = re.sub(r"(?m)^([ \t]*)uid=([^\s]+)", replace, snapshot)
            return result(snapshot, snapshot=snapshot)
        if tool == "take_screenshot":
            return {"content": [block for block in reply["content"] if block["type"] == "image"]}
        return result("Operation complete")


def result(message, **structured):
    return {"content": [{"type": "text", "text": message}], "structuredContent": structured}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_):
        pass

    def do_GET(self):
        if not self.server.fixtures or not re.fullmatch(r"/fixture/[A-Za-z0-9_-]{32}", self.path):
            self.send_error(404)
            return
        content = FIXTURE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        auth = self.headers.get("Authorization", "")
        admin = hmac.compare_digest(auth, "Bearer " + self.server.admin_key)
        if self.path != "/rpc" or not (admin or hmac.compare_digest(auth, "Bearer " + self.server.key)):
            self.send_error(403)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(length))
            if data.get("action") in ADMIN and not admin:
                raise ValueError("Operator authorization required")
            reply = {"result": self.server.broker.submit(data)}
        except Exception as exc:
            reply = {"error": str(exc) if isinstance(exc, ValueError) else "Broker request unavailable"}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())


def serve(profile, fixtures):
    # The broker inherits the original Profile-lifetime lock.
    with lock(f"mcp-{profile}", blocking=False):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.fixtures = fixtures
            server.key = token()
            server.admin_key = token()
            server.broker = Broker(profile, server)
            worker = threading.Thread(target=server.broker.dispatch, daemon=True)
            worker.start()
            if os.name != "nt":
                import signal

                signal.signal(signal.SIGTERM, lambda *_: threading.Thread(
                    target=server.shutdown, daemon=True).start())
            save(record(profile), {"port": server.server_port, "key": server.key})
            save(record(profile, True), {"port": server.server_port, "key": server.admin_key})
            try:
                server.serve_forever()
            finally:
                record(profile).unlink(missing_ok=True)
                record(profile, True).unlink(missing_ok=True)
                server.broker.stopping = True
                worker.join(timeout=20)
                server.broker.invalidate()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["serve", "status", *sorted(ADMIN)])
    parser.add_argument("--profile", default="default")
    parser.add_argument("--page")
    parser.add_argument("--target")
    parser.add_argument("--store")
    parser.add_argument("--client")
    parser.add_argument("--task")
    parser.add_argument("--marker")
    parser.add_argument("--fixtures", action="store_true")
    args = parser.parse_args()
    setup()
    try:
        if args.action == "serve":
            serve(args.profile, args.fixtures)
        else:
            print(json.dumps(rpc(args.profile, args.action, page=args.page, target=args.target,
                                 store=args.store, client=args.client, task=args.task, marker=args.marker), indent=2))
    except (OSError, ValueError) as exc:
        sys.exit(f"BLOCKED: {exc}")


if __name__ == "__main__":
    main()
