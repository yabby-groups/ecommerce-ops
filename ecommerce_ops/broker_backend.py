"""Bounded stdio connection to the pinned official Chrome DevTools MCP."""
import json
import os
import queue
import subprocess
import threading

from .cdp import node
from .local import ROOT, child_environment

ENTRY = ROOT / "node_modules/chrome-devtools-mcp/out/Default/gen/src/bin/chrome-devtools-mcp.js"


class Backend:
    def __init__(self, url, mapping, log):
        self.mapping = mapping
        self.output = queue.Queue()
        self.counter = 0
        env = child_environment() | {"ECOMMERCE_OPS_TARGET_MAP": str(mapping)}
        with log.open("ab") as stderr:
            self.child = subprocess.Popen(
                [node(), "--import", ROOT / "ecommerce_ops/mcp_targets.mjs", ENTRY,
                 "--browserUrl", url, "--no-usage-statistics", "--no-performance-crux",
                 "--no-category-network", "--no-category-emulation"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, env=env,
            )
        threading.Thread(target=self.read, daemon=True).start()
        try:
            result = self.request("initialize", {
                "protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "ecommerce-ops-broker", "version": "2"},
            })
            if result["serverInfo"]["version"] != "1.14.0":
                raise RuntimeError("Unsupported Chrome DevTools MCP version")
            self.send({"method": "notifications/initialized"})
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.child.poll() is None:
            self.child.kill()
        self.child.wait(timeout=3)
        self.child.stdin.close()
        self.child.stdout.close()
        self.mapping.unlink(missing_ok=True)

    def read(self):
        try:
            for line in self.child.stdout:
                self.output.put(json.loads(line))
        finally:
            self.output.put(None)

    def send(self, message):
        self.child.stdin.write((json.dumps({"jsonrpc": "2.0"} | message) + "\n").encode())
        self.child.stdin.flush()

    def request(self, method, params):
        self.counter += 1
        self.send({"id": self.counter, "method": method, "params": params})
        while True:
            try:
                reply = self.output.get(timeout=10)
            except queue.Empty as exc:
                raise RuntimeError("Official MCP timed out") from exc
            if reply is None:
                raise RuntimeError("Official MCP disconnected")
            if reply.get("id") == self.counter:
                if "error" in reply:
                    raise RuntimeError("Official MCP rejected request")
                return reply["result"]

    def call(self, name, **arguments):
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise RuntimeError(f"Official MCP {name} failed")
        return result

    def pages(self):
        self.mapping.unlink(missing_ok=True)
        self.call("list_pages")
        entries = json.loads(self.mapping.read_text())
        return {entry["target"]: entry for entry in entries if "target" in entry}
