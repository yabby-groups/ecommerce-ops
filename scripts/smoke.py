"""Exercise the project launcher and official MCP over stdio on a local fixture."""
from contextlib import contextmanager
import json
import os
import subprocess
import sys

from ecommerce_ops.local import ROOT, setup


@contextmanager
def client(probe=False, profile="default"):
    env = dict(os.environ) | {"ECOMMERCE_OPS_PROFILE": profile}
    if probe:
        env["ECOMMERCE_OPS_MCP_PROBE"] = "1"
    with subprocess.Popen([sys.executable, "-m", "ecommerce_ops.mcp"], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env) as child:
        counter = 0

        def request(method, params, notification=False, allow_error=False):
            nonlocal counter
            counter += 1
            message = dict(jsonrpc="2.0", method=method, params=params)
            if not notification:
                message["id"] = counter
            child.stdin.write(json.dumps(message) + "\n")
            child.stdin.flush()
            if notification:
                return
            for line in child.stdout:
                response = json.loads(line)
                if response.get("id") != counter:
                    continue
                if allow_error:
                    return response
                if "error" in response or response["result"].get("isError"):
                    raise RuntimeError(str(response))
                return response["result"]
            raise RuntimeError("MCP exited before replying")

        request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                               "clientInfo": {"name": "ecommerce-ops-smoke", "version": "1"}})
        request("notifications/initialized", {}, notification=True)
        assert any(tool["name"] == "take_snapshot" for tool in request("tools/list", {})["tools"])
        try:
            yield request
        finally:
            child.stdin.close()
            child.wait(timeout=15)


if __name__ == "__main__":
    setup()
    if sys.argv[1:] == ["--probe"]:
        with client() as request:
            request("tools/call", {"name": "list_pages"})
    elif len(sys.argv) == 3 and sys.argv[1] == "--profile":
        from scripts.broker_smoke import run

        run(sys.argv[2])
    else:
        sys.exit("Use --probe for production or --profile NAME with a fixture broker.")
