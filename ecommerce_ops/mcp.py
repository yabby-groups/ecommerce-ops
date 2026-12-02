"""Guard project ownership and handoff around the official stdio MCP server."""
import json
import os
import subprocess
import sys
import threading

from . import browser
from .cdp import node
from .local import ROOT, child_environment, lock, setup

ENTRY = ROOT / "node_modules/chrome-devtools-mcp/out/Default/gen/src/bin/chrome-devtools-mcp.js"


def serve(profile):
    url, _ = browser.endpoint(profile)
    child = subprocess.Popen(
        [node(), ENTRY, "--browserUrl", url, "--no-usage-statistics",
         "--no-performance-crux", "--no-category-network", "--no-category-emulation"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=child_environment(),
    )
    output_lock = threading.Lock()
    pending = {}
    idle = threading.Condition()

    def output(line):
        with output_lock:
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()

    def forward():
        try:
            for line in child.stdout:
                message = json.loads(line)
                output(line)
                with idle:
                    pending.pop(message.get("id"), None)
                    idle.notify_all()
        finally:
            with idle:
                pending.clear()
                idle.notify_all()

    reader = threading.Thread(target=forward, daemon=True)
    reader.start()
    try:
        for line in sys.stdin.buffer:
            message = json.loads(line)
            if message.get("method") == "tools/call":
                with lock(f"browser-{profile}"), idle:
                    header = {"jsonrpc": "2.0", "id": message.get("id")}
                    reason = None
                    if browser.paused(profile):
                        reason = "Browser is paused for human handoff"
                    else:
                        try:
                            if browser.endpoint(profile)[0] != url:
                                reason = "Browser endpoint changed. Restart the Codex session."
                        except (ValueError, RuntimeError, OSError):
                            reason = "Cannot verify original browser. See prompts/RECOVERY.md."
                    if reason:
                        output((json.dumps(header | {"error": {"code": -32000, "message": reason}}) + "\n").encode())
                        continue
                    request_id = message["id"]
                    pending[request_id] = True
                    child.stdin.write(line)
                    child.stdin.flush()
                    # Pause acquires the same cross-process lock after the current action drains.
                    idle.wait_for(lambda: request_id not in pending)
            else:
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
    profile = os.getenv("ECOMMERCE_OPS_PROFILE", "default")
    browser.paths(profile)
    with lock(f"mcp-{profile}"):
        serve(profile)
