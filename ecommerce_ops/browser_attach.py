"""Opt-in, read-only tab discovery through official Chrome autoConnect."""
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
from urllib.parse import urlsplit

import psutil

from . import browser
from .browser_migration import chrome_directory, clean_url, report
from .local import ROOT, RUN, child_environment, lock, save


def state_file(profile):
    return RUN / "browser" / f"{profile}.attach.json"


def verify(state):
    binary = browser.chrome_path()
    executable = binary.with_name("chrome") if sys.platform.startswith("linux") else binary
    if not executable.is_file():
        executable = binary
    process = psutil.Process(state["pid"])
    if (process.create_time() != state["created"]
            or os.path.normcase(str(Path(process.exe()).resolve())) != os.path.normcase(str(executable))):
        raise ValueError("Chrome process identity changed")
    arguments = process.cmdline()
    if any(argument.startswith(("--type=", "--user-data-dir", "--remote-debugging-"))
           for argument in arguments[1:]):
        raise ValueError("Select the existing Stable browser process using the standard Chrome location")
    directory = chrome_directory()
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("The standard Chrome user data directory could not be verified")
    port_file = directory / "DevToolsActivePort"
    if port_file.is_symlink():
        raise ValueError("Unexpected Chrome DevTools port file")
    try:
        port = int(port_file.read_text(encoding="utf-8").splitlines()[0])
    except (OSError, IndexError, ValueError) as exc:
        raise ValueError("Enable official remote debugging in chrome://inspect/#remote-debugging") from exc
    addresses = {listener.laddr.ip for listener in process.net_connections()
                 if listener.status == psutil.CONN_LISTEN and listener.laddr.port == port}
    if not 1 <= port <= 65535 or not addresses or addresses - {"127.0.0.1", "::1"}:
        raise ValueError("Could not verify the Chrome process owns a loopback DevTools listener")
    return directory


def versions():
    binary = browser.chrome_path()
    if os.name == "nt":
        # Stable installs its versioned binaries alongside chrome.exe.
        candidates = [path.name for path in binary.parent.iterdir() if (path / "chrome.dll").is_file()]
        if len(candidates) != 1:
            raise ValueError("Chrome version is ambiguous. Complete the Chrome update and retry")
        output = candidates[0]
    elif sys.platform == "darwin":
        with (binary.parent.parent / "Info.plist").open("rb") as metadata:
            output = plistlib.load(metadata)["CFBundleShortVersionString"]
    else:
        output = subprocess.check_output([binary, "--version"], text=True, timeout=10,
                                         env=child_environment(), stderr=subprocess.DEVNULL)
    chrome = re.search(r"(\d+)\.\d+\.\d+\.\d+", output)
    package = "node_modules/chrome-devtools-mcp/package.json"
    mcp = json.loads((ROOT / package).read_text(encoding="utf-8"))["version"]
    expected = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["dependencies"]["chrome-devtools-mcp"]
    if not chrome or int(chrome[1]) < 144 or mcp != expected:
        raise ValueError("Attach requires Chrome 144+ and the project's pinned Chrome DevTools MCP")
    return chrome[0], mcp


class AttachScope:
    def __init__(self, profile):
        self.path = state_file(profile)
        self.state = json.loads(self.path.read_text(encoding="utf-8"))
        self.directory = verify(self.state)

    def check(self, message):
        params = message.get("params", {})
        if params.get("name") != "list_pages" or params.get("arguments"):
            return "Attached Chrome permits only scoped tab discovery"
        try:
            if json.loads(self.path.read_text(encoding="utf-8")) != self.state:
                return "Attach authorization changed. Restart the attached MCP session."
            verify(self.state)
        except (OSError, ValueError, psutil.Error):
            return "Attach authorization or Chrome process is unavailable."
        return None

    def response(self, message, tool):
        pages = message.get("result", {}).get("structuredContent", {}).get("pages")
        if not isinstance(pages, list) or message["result"].get("isError"):
            message.pop("error", None)
            message["result"] = {"isError": True, "content": [{"type": "text", "text":
                                 "Official autoConnect failed. Check Chrome's remote debugging authorization."}]}
            return
        urls = set(self.state["urls"])
        filtered = {"pages": [{"id": page["id"], "url": page["url"]} for page in pages
                              if page.get("url") in urls]}
        message["result"] = {"structuredContent": filtered,
                             "content": [{"type": "text", "text": json.dumps(filtered)}]}


def probe(profile):
    packets = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {},
         "clientInfo": {"name": "ecommerce-ops-attach", "version": "1"}}},
        {"method": "notifications/initialized", "params": {}},
        {"id": 2, "method": "tools/call", "params": {"name": "list_pages", "arguments": {}}},
    ]
    payload = "".join(json.dumps({"jsonrpc": "2.0", **packet}) + "\n" for packet in packets)
    run = subprocess.run([sys.executable, "-m", "ecommerce_ops.mcp", "--attach", profile],
                         input=payload, capture_output=True, text=True, timeout=90,
                         env=child_environment() | {"ECOMMERCE_OPS_MCP_PROBE": "1"})
    for line in run.stdout.splitlines():
        response = json.loads(line)
        if response.get("id") == 2:
            return response.get("result", {}).get("structuredContent", {}).get("pages", [])
    return []


def attach(args):
    path = state_file(args.profile)
    guard = f"attach-setup-{args.profile}"
    with lock(guard, blocking=False):
        if args.detach:
            with lock(f"browser-attach-{args.profile}"):
                path.unlink(missing_ok=True)
            return report(args.profile, "attach", state="DETACHED")
        if not args.authorize or not args.pid or not args.url:
            raise ValueError("Specify --pid, --url and --authorize after confirming the existing Chrome scope")
        if path.exists():
            raise ValueError("Detach the existing authorization before connecting again")
        urls = [clean_url(url) for url in args.url]
        if any(urlsplit(url).scheme != "https" for url in urls):
            raise ValueError("Authorize exact HTTPS tab URLs")
        try:
            chrome, mcp = versions()
            state = {"pid": args.pid, "created": psutil.Process(args.pid).create_time(),
                     "urls": list(dict.fromkeys(urls))}
            verify(state)
        except (OSError, ValueError, psutil.Error, subprocess.SubprocessError) as exc:
            reason = str(exc) if isinstance(exc, ValueError) else "Process identity or version check failed"
            return report(args.profile, "attach", state="BLOCKED", reason=reason)
        save(path, state)
        connected = False
        try:
            pages = probe(args.profile)
            connected = {page["url"] for page in pages} == set(urls)
            if connected:
                return report(args.profile, "attach", state="PASS", chrome=chrome, mcp=mcp,
                              pages=pages, pid=args.pid, scope="read-only tab discovery",
                              isolation="explicit exception for the selected existing Chrome process",
                              human_shared_browser="UNKNOWN", shop_sessions="UNKNOWN")
        except (subprocess.SubprocessError, OSError, ValueError):
            pass
        finally:
            if not connected:
                path.unlink(missing_ok=True)
        return report(args.profile, "attach", state="BLOCKED", chrome=chrome, mcp=mcp,
                      reason="Check the Chrome authorization dialog and open all exact authorized URLs")
