"""Project stdio MCP adapter. Browser ownership stays in the broker."""
import json
import os
from pathlib import Path
import sys
import threading

from . import browser, broker
from .local import lock, save, setup


def serve(profile):
    session = None
    scope_path = os.getenv("ECOMMERCE_OPS_SCOPE")
    scope = json.loads(Path(scope_path).read_text()) if scope_path else None
    snapshots = 0
    done = threading.Event()

    def heartbeat():
        while not done.wait(10):
            try:
                broker.rpc(profile, "heartbeat", session)
            except (OSError, ValueError):
                return

    try:
        for line in sys.stdin:
            message = json.loads(line)
            if "id" not in message:
                continue
            reply = {"jsonrpc": "2.0", "id": message["id"]}
            params = message.get("params", {})
            try:
                method = message["method"]
                if method == "initialize":
                    if session is not None:
                        raise ValueError("Adapter already initialized")
                    registration = broker.rpc(profile, "register",
                                              name=params.get("clientInfo", {}).get("name", "MCP"),
                                              scope=scope)
                    session = registration["session"]
                    threading.Thread(target=heartbeat, daemon=True).start()
                    result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                              "serverInfo": {"name": "ecommerce_ops_browser", "version": "2.0.0"}}
                elif method == "tools/list" and session:
                    result = {"tools": [definition(name, fields) for name, fields in broker.TOOLS.items()]}
                elif method == "tools/call" and session:
                    result = broker.rpc(profile, "call", session, tool=params["name"],
                                        arguments=params.get("arguments", {}))
                    if scope and params["name"] == "take_snapshot" and result["structuredContent"]["snapshot"]:
                        snapshots += 1
                        save(Path(scope["receipt"]), {"snapshots": snapshots})
                elif method == "ping":
                    result = {}
                else:
                    raise ValueError("MCP method unavailable")
                reply["result"] = result
            except (OSError, ValueError, KeyError) as exc:
                reply["error"] = {"code": -32000, "message": str(exc)}
            print(json.dumps(reply), flush=True)
    finally:
        done.set()
        if session:
            try:
                broker.rpc(profile, "disconnect", session)
            except (OSError, ValueError):
                pass


def definition(name, fields):
    descriptions = {
        "list_pages": "List pages assigned to this browser session.",
        "new_page": "Open a background page on the broker's local acceptance fixture.",
        "select_page": "Select an assigned page without changing Chrome focus.",
        "take_snapshot": "Read an assigned page. Use the new element handles for subsequent actions.",
        "take_screenshot": "Capture the assigned page.",
        "navigate_page": "Reload the assigned acceptance fixture.",
        "click": "Click an element on the acceptance fixture using a fresh handle.",
        "fill": "Fill an element on the acceptance fixture using a fresh handle.",
        "close_page": "Close an assigned acceptance fixture.",
    }
    return {"name": name, "description": descriptions[name],
            "inputSchema": {"type": "object", "additionalProperties": False, "required": list(fields),
                            "properties": {field: {"type": "string"} for field in fields}}}


if __name__ == "__main__":
    setup()
    if len(sys.argv) == 3 and sys.argv[1] == "--attach":
        from .mcp_attach import serve as attach

        profile = sys.argv[2]
        browser.paths(profile)
        with lock(f"mcp-attach-{profile}", blocking=False):
            attach(profile)
    elif len(sys.argv) == 1:
        serve(os.getenv("ECOMMERCE_OPS_PROFILE", "default"))
    else:
        sys.exit("Usage: python -m ecommerce_ops.mcp [--attach PROFILE]")
