"""Guard project ownership and handoff around the official stdio MCP server."""
import json
import subprocess
import sys
import threading

from .cdp import node
from .local import child_environment, lock

from .broker_backend import ENTRY


def serve(profile):
    from .browser_attach import AttachScope

    scope = AttachScope(profile)
    connection = ["--autoConnect", "--userDataDir", str(scope.directory)]
    child = subprocess.Popen(
        [node(), ENTRY, *connection, "--no-usage-statistics",
         "--no-performance-crux", "--no-category-network", "--no-category-emulation"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, env=child_environment(),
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
                    if not tool and message.get("method"):
                        continue
                    if message.get("id") in listings:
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
                with lock(f"browser-attach-{profile}"), idle:
                    header = {"jsonrpc": "2.0", "id": message.get("id")}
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
