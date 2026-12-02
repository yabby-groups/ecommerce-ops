"""Exercise the project launcher and official MCP over stdio on a local fixture."""
from contextlib import contextmanager
from functools import partial
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import re
import subprocess
import sys
from threading import Thread

from ecommerce_ops import browser
from ecommerce_ops.local import ROOT, RUN, now, save, setup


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


def run(profile="default"):
    setup()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT / "tests"))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/fixture.html"
    report = {}

    def call(name, **arguments):
        result = request("tools/call", {"name": name, "arguments": arguments})
        return "\n".join(block["text"] for block in result["content"] if block["type"] == "text")

    def fixture_page():
        return int(re.search(r"(?m)^(\d+):[^\n]*" + re.escape(url) + r"(?:\)| |$)", call("list_pages"))[1])

    try:
        initial = browser.start(profile)
        token = "shared-sample-" + now()
        with client(profile=profile) as request:
            call("new_page", url=url)
            page = fixture_page()
            snapshot = call("take_snapshot", pageId=page)
            field = re.search(r'uid=(\S+) textbox "Shared sample"', snapshot)[1]
            button = re.search(r'uid=(\S+) button "Save sample"', snapshot)[1]
            call("fill", pageId=page, uid=field, value=token)
            call("click", pageId=page, uid=button)
            call("navigate_page", pageId=page, type="reload")
            assert token in call("take_snapshot", pageId=page)
            image = RUN / "temp/mcp-test.png"
            call("take_screenshot", pageId=page, filePath=str(image))
            assert image.read_bytes().startswith(b"\x89PNG")
            assert url in call("list_pages")
            call("new_page", url=url + "?tab=2")
            pages = call("list_pages")
            assert url in pages and "?tab=2" in pages
            report["mcp_interactions"] = "PASS"
            browser.handoff(profile, True)
            try:
                assert "paused" in request("tools/call", {"name": "list_pages"}, allow_error=True)["error"]["message"]
            finally:
                browser.handoff(profile, False)
            call("take_snapshot", pageId=page)
            report["pause_resume"] = "PASS"
        with client(profile=profile) as request:
            assert "?tab=2" in call("list_pages")
            assert browser.status(profile)["url"] == initial["url"]
            report["stdio_disconnect_reconnect"] = "PASS"
            browser.stop(profile)
            restarted = browser.start(profile)
            if restarted["url"] != initial["url"]:
                response = request("tools/call", {"name": "list_pages"}, allow_error=True)
                assert "changed" in response["error"]["message"]
                report["port_change_refusal"] = "PASS"
        with client(profile=profile) as request:
            call("new_page", url=url)
            page = fixture_page()
            assert token in call("take_snapshot", pageId=page)
            report["chrome_restart_local_storage"] = "PASS"
        report["human_shared_session"] = "UNKNOWN"
        report["codex_live_mcp"] = "UNKNOWN"
    finally:
        save(RUN / "logs/mcp-smoke.json", report)
        server.shutdown()
        server.server_close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["--probe"]:
        with client(probe=True) as request:
            request("tools/call", {"name": "list_pages"})
    elif len(sys.argv) == 3 and sys.argv[1] == "--profile":
        run(sys.argv[2])
    else:
        run()
