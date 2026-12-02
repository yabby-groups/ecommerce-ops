"""Guard project ownership and handoff around the official stdio MCP server."""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

from . import browser
from .cdp import node
from .local import ROOT, child_environment, lock, save, setup

ENTRY = ROOT / "node_modules/chrome-devtools-mcp/out/Default/gen/src/bin/chrome-devtools-mcp.js"


class ScheduledScope:
    def __init__(self, path):
        self.data = json.loads(Path(path).read_text())
        self.calls = self.data["calls"]
        self.pages = set()
        self.snapshots = 0

    def check(self, message):
        from .scheduler import desktop_session, page_target

        if os.getenv("ECOMMERCE_OPS_DESKTOP") and not desktop_session("session-active"):
            return "The local graphical session is unavailable or locked."

        if self.calls <= 0:
            return "Scheduled MCP call limit reached"
        self.calls -= 1
        params = message.get("params", {})
        tool = params.get("name")
        arguments = params.get("arguments", {})
        if tool not in {"list_pages", "take_snapshot"}:
            return "Scheduled tasks permit only scoped page observation"
        try:
            if page_target(self.data["url"]) != self.data["target"]:
                raise ValueError("CDP target changed")
        except (OSError, RuntimeError, ValueError):
            return "Assigned page changed. Operator verification required."
        if tool == "take_snapshot" and (set(arguments) != {"pageId"}
                                       or arguments["pageId"] not in self.pages):
            return "Snapshot requires the assigned pageId from list_pages"
        return None

    def response(self, message, tool):
        result = message.get("result")
        if not result or result.get("isError"):
            return
        structured = result.get("structuredContent", {})
        if tool == "list_pages":
            pages = [page for page in structured.get("pages", []) if page["url"] == self.data["url"]]
            self.pages = {page["id"] for page in pages} if len(pages) == 1 else set()
            result["structuredContent"] = {"pages": pages if self.pages else []}
            result["content"] = [{"type": "text", "text": json.dumps(result["structuredContent"])}]
        elif tool == "take_snapshot" and structured.get("snapshot"):
            self.snapshots += 1
            save(Path(self.data["receipt"]), {"snapshots": self.snapshots})


def serve(profile, attached=False):
    scope_path = os.getenv("ECOMMERCE_OPS_SCOPE")
    if attached:
        from .browser_attach import AttachScope

        if scope_path:
            raise ValueError("Scheduled tasks require the project Chrome")
        scope = AttachScope(profile)
        connection = ["--autoConnect", "--userDataDir", str(scope.directory)]
    else:
        scope = ScheduledScope(scope_path) if scope_path else None
        url, _ = browser.endpoint(profile)
        instance = browser.identity(profile)[2]
        connection = ["--browserUrl", url]
    child = subprocess.Popen(
        [node(), ENTRY, *connection, "--no-usage-statistics",
         "--no-performance-crux", "--no-category-network", "--no-category-emulation"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL if attached else None, env=child_environment(),
    )
    output_lock = threading.Lock()
    pending = {}
    listings = set()
    idle = threading.Condition()

    def output(line):
        with output_lock:
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()

    def forward():
        try:
            for line in child.stdout:
                message = json.loads(line)
                with idle:
                    tool = pending.pop(message.get("id"), None)
                    if scope and tool:
                        scope.response(message, tool)
                        line = (json.dumps(message) + "\n").encode()
                    if attached and not tool and message.get("method"):
                        continue
                    if attached and message.get("id") in listings:
                        listings.discard(message["id"])
                        tools = message.get("result", {}).get("tools", [])
                        if "result" in message:
                            message["result"]["tools"] = [item for item in tools if item["name"] == "list_pages"]
                            line = (json.dumps(message) + "\n").encode()
                    output(line)
                    idle.notify_all()
        finally:
            if child.poll() is None:
                child.terminate()
            with idle:
                pending.clear()
                idle.notify_all()

    reader = threading.Thread(target=forward, daemon=True)
    reader.start()
    try:
        for line in sys.stdin.buffer:
            message = json.loads(line)
            if message.get("method") == "tools/call":
                with lock(f"browser-attach-{profile}" if attached else f"browser-{profile}"), idle:
                    header = {"jsonrpc": "2.0", "id": message.get("id")}
                    reason = None
                    if not attached and browser.paused(profile):
                        reason = "Browser is paused for human handoff"
                    elif not attached:
                        try:
                            if (browser.endpoint(profile)[0] != url
                                    or browser.identity(profile)[2] != instance):
                                reason = "Browser endpoint changed. Restart the Codex session."
                        except (ValueError, RuntimeError, OSError):
                            reason = "Cannot verify original browser. See prompts/RECOVERY.md."
                    if not reason and scope:
                        reason = scope.check(message)
                    if reason:
                        output((json.dumps(header | {"error": {"code": -32000, "message": reason}}) + "\n").encode())
                        continue
                    request_id = message["id"]
                    pending[request_id] = message["params"]["name"]
                    child.stdin.write(line)
                    child.stdin.flush()
                    # Pause acquires the same cross-process lock after the current action drains.
                    idle.wait_for(lambda: request_id not in pending)
            else:
                if attached:
                    method = message.get("method")
                    if method not in {"initialize", "notifications/initialized", "tools/list", "ping"}:
                        if "id" in message:
                            error = {"jsonrpc": "2.0", "id": message["id"],
                                     "error": {"code": -32601, "message": "Method unavailable for attached Chrome"}}
                            output((json.dumps(error) + "\n").encode())
                        continue
                    if method == "tools/list":
                        with idle:
                            listings.add(message["id"])
                child.stdin.write(line)
                child.stdin.flush()
    finally:
        child.stdin.close()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait(timeout=5)
        reader.join(timeout=2)


if __name__ == "__main__":
    setup()
    attached = len(sys.argv) == 3 and sys.argv[1] == "--attach"
    if len(sys.argv) != 1 and not attached:
        sys.exit("Usage: python -m ecommerce_ops.mcp [--attach PROFILE]")
    profile = sys.argv[2] if attached else os.getenv("ECOMMERCE_OPS_PROFILE", "default")
    namespace = "mcp-attach" if attached else "mcp"
    browser.paths(profile)
    try:
        with lock(f"{namespace}-{profile}", blocking=os.getenv("ECOMMERCE_OPS_MCP_PROBE") != "1"):
            serve(profile, attached)
    except BlockingIOError:
        sys.exit("BLOCKED another MCP session owns the Profile")
