import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.request import ProxyHandler, build_opener

import psutil

from .local import ROOT, RUN, child_environment, lock, now, save

HTTP = build_opener(ProxyHandler({}))


def chrome_path():
    if sys.platform == "darwin":
        candidates = [Path(base) / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
                      for base in (Path("/"), Path.home())]
    elif os.name == "nt":
        candidates = [Path(os.environ[key]) / "Google/Chrome/Application/chrome.exe"
                      for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")
                      if key in os.environ]
    else:
        candidates = [Path(path) for name in ("google-chrome-stable", "google-chrome")
                      if (path := shutil.which(name))]
        candidates.append(RUN / "tools/google-chrome/opt/google/chrome/google-chrome")
    for path in candidates:
        if path.is_file():
            return path.resolve()
    raise RuntimeError("Google Chrome Stable was not found")


def paths(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", name):
        raise ValueError("Invalid profile name")
    return RUN / "browser/profiles" / name, RUN / "browser" / f"{name}.json"


def debug_port():
    setting = RUN / "browser" / "debug-port"
    port = int(setting.read_text(encoding="utf-8").strip()) if setting.exists() else 0
    if not 0 <= port <= 65535:
        raise ValueError("Debug port must be between 0 and 65535")
    return port


def uses_profile(process, profile):
    try:
        argument = f"--user-data-dir={profile}"
        return argument in process.cmdline()
    except (psutil.Error, OSError):
        return False


def owned(process, profile, binary):
    try:
        # Google Stable launches the actual ELF binary beside its shell wrapper.
        executable = binary.with_name("chrome") if sys.platform.startswith("linux") else binary
        if not executable.is_file():
            executable = binary
        return (Path(process.exe()).resolve() == executable
                and f"--user-data-dir={profile}" in process.cmdline()
                and f"--remote-debugging-port={debug_port()}" in process.cmdline())
    except (psutil.Error, OSError):
        return False


def identity(name="default"):
    profile, state_file = paths(name)
    if not state_file.is_file():
        raise RuntimeError("No project browser record")
    state = json.loads(state_file.read_text(encoding="utf-8"))
    try:
        process = psutil.Process(state["pid"])
        if process.create_time() != state["created"] or not owned(process, profile, chrome_path()):
            raise RuntimeError("Browser process identity mismatch")
        return process, profile, state
    except psutil.Error as exc:
        raise RuntimeError("Cannot verify project browser process") from exc


def endpoint(name="default"):
    process, profile, _ = identity(name)
    port = debug_port()
    lines = [] if port else (profile / "DevToolsActivePort").read_text().splitlines()
    if not port:
        port = int(lines[0])
    if not 1 <= port <= 65535:
        raise RuntimeError("Invalid DevTools port")
    listeners = [c.laddr.ip for c in process.net_connections()
                 if c.status == psutil.CONN_LISTEN and c.laddr.port == port]
    if "127.0.0.1" not in listeners or set(listeners) - {"127.0.0.1", "::1"}:
        raise RuntimeError("DevTools listener ownership or loopback binding could not be verified")
    url = f"http://127.0.0.1:{port}"
    with HTTP.open(url + "/json/version", timeout=2) as response:
        info = json.load(response)
    if (not info.get("Browser", "").startswith("Chrome/")
            or not info.get("webSocketDebuggerUrl", "").startswith(f"ws://127.0.0.1:{port}/devtools/browser/")
            or (lines and info["webSocketDebuggerUrl"] != f"ws://127.0.0.1:{port}{lines[1]}")):
        raise RuntimeError("Chrome version or DevTools endpoint identity mismatch")
    return url, info["Browser"]


def arguments(binary, profile):
    options = [str(binary), f"--user-data-dir={profile}", f"--remote-debugging-port={debug_port()}",
               "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check"]
    if os.getenv("ECOMMERCE_OPS_PERSISTENT_X11") == "1":
        return options + ["--ozone-platform=x11", "--restore-last-session"]
    if (desktop := os.getenv("ECOMMERCE_OPS_DESKTOP")) in {"wayland", "x11"}:
        return options + [f"--ozone-platform={desktop}", "--restore-last-session"]
    return options + (["--restore-last-session"] if sys.platform == "darwin" else ["about:blank"])


def mac_window(process, action):
    script = """
ObjC.import("AppKit");
function run(args) {
    const app = $.NSRunningApplication.runningApplicationWithProcessIdentifier(Number(args[0]));
    if (app.processIdentifier !== Number(args[0])) throw Error("Chrome is outside this GUI session");
    if (args[1] === "hide" && !app.hidden) app.hide;
    if (args[1] === "show") {
        app.unhide;
        if (!app.activateWithOptions(0)) throw Error("Chrome activation failed");
    }
    return JSON.stringify({hidden: app.hidden});
}
"""
    result = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", script,
                             str(process.pid), action], capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout)["hidden"]


def set_mac_window(process, action):
    if action == "show":
        mac_window(process, action)
    until = time.monotonic() + 3
    while mac_window(process, "status") != (action == "hide"):
        mac_window(process, action)
        if time.monotonic() >= until:
            raise RuntimeError(f"Chrome window did not {action}")
        time.sleep(0.1)


def visibility(name, action):
    if sys.platform != "darwin":
        raise RuntimeError("Use the desktop window controls on this platform")
    with lock(f"browser-{name}"):
        set_mac_window(identity(name)[0], action)
        return status(name)


def hide(name):
    return visibility(name, "hide")


def show(name):
    return visibility(name, "show")


def start(name="default"):
    with lock(f"browser-{name}"):
        return _start(name)


def _start(name):
    profile, state_file = paths(name)
    binary = chrome_path()
    profile.mkdir(exist_ok=True)
    running = [p for p in psutil.process_iter() if owned(p, profile, binary)]
    if len(running) > 1:
        raise RuntimeError("Multiple matching Chrome processes")
    if running:
        process = running[0]
    else:
        if any(uses_profile(p, profile) for p in psutil.process_iter()):
            raise RuntimeError("Profile already in use by another browser invocation")
        if port := debug_port():
            import socket

            with socket.socket() as probe:
                try:
                    probe.bind(("127.0.0.1", port))
                except OSError as exc:
                    raise RuntimeError(f"Chrome debugging port {port} is already in use") from exc
        if sys.platform.startswith("linux") and not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
            raise RuntimeError("Linux graphical desktop is required")
        (profile / "DevToolsActivePort").unlink(missing_ok=True)
        if sys.platform == "darwin":
            log_path = RUN / "logs" / f"chrome-{name}.log"
            subprocess.run(["/usr/bin/open", "-gnj", "-a", str(binary.parents[2]),
                            "-o", str(log_path), "--stderr", str(log_path),
                            "--args", *arguments(binary, profile)[1:]],
                           check=True, timeout=10)
            until = time.monotonic() + 10
            while not (running := [p for p in psutil.process_iter() if owned(p, profile, binary)]):
                if time.monotonic() >= until:
                    raise RuntimeError("Project Chrome did not start in the macOS GUI session")
                time.sleep(0.2)
            if len(running) != 1:
                raise RuntimeError("Multiple matching Chrome processes")
            process = running[0]
        else:
            process = launch_chrome(name, binary, profile)
    save(state_file, {"pid": process.pid, "created": process.create_time()})
    until = time.monotonic() + 12
    while True:
        try:
            endpoint(name)
            break
        except (OSError, RuntimeError, ValueError, psutil.Error, IndexError) as exc:
            if not process.is_running() or time.monotonic() >= until:
                raise RuntimeError(f"Chrome DevTools unavailable: {exc}") from exc
            time.sleep(0.3)
    if sys.platform == "darwin" and not paused(name):
        set_mac_window(process, "hide")
    return status(name)


def launch_chrome(name, binary, profile):
    options = ({"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
               if os.name == "nt" else {"start_new_session": True})
    with (RUN / "logs" / f"chrome-{name}.log").open("ab") as log:
        child = subprocess.Popen(arguments(binary, profile), stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=log, env=child_environment(), **options)
    return psutil.Process(child.pid)


def stop(name):
    with lock(f"browser-{name}"):
        process, _, _ = identity(name)
        from .cdp import close_browser

        close_browser(endpoint(name)[0])
        process.wait(15)
        paths(name)[1].unlink(missing_ok=True)


def handoff(name, paused):
    from . import broker

    if broker.record(name, True).exists():
        broker.rpc(name, "pause" if paused else "resume")
    else:
        write_handoff(name, paused)
    return status(name)


def takeover(name):
    handoff(name, True)
    return show(name) if sys.platform == "darwin" else status(name)


def write_handoff(name, paused):
    with lock(f"browser-{name}"):
        paths(name)
        save(RUN / "browser" / f"{name}.handoff.json",
             {"paused": paused, "changed": now(), "generation": time.time_ns(),
              "fresh_snapshot_required": True})


def paused(name):
    paths(name)
    path = RUN / "browser" / f"{name}.handoff.json"
    return path.is_file() and json.loads(path.read_text(encoding="utf-8"))["paused"]


def status(name):
    url, version = endpoint(name)
    result = {"profile": name, "url": url, "version": version, "paused": paused(name)}
    if sys.platform == "darwin":
        try:
            result["hidden"] = mac_window(identity(name)[0], "status")
        except (RuntimeError, subprocess.TimeoutExpired):
            result["hidden"] = None
        result["mode"] = ("Takeover" if result["paused"] else
                          {True: "Background", False: "Visible"}.get(result["hidden"], "UNKNOWN"))
    return result


def agent(name, session, command):
    """Run the macOS pilot's pinned agent-browser under the existing browser lock."""
    if sys.platform != "darwin":
        raise RuntimeError("Use the deployed agent-browser entry point on this platform")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", session):
        raise ValueError("Invalid agent-browser session")
    if command[:1] == ["--"]:
        command = command[1:]
    if not command or command[0].startswith("-"):
        raise ValueError("Supply an agent-browser page command")
    if command[0] == "close":
        raise ValueError("Use browser stop or close a confirmed temporary tab by ID")
    with lock(f"browser-{name}"):
        if paused(name):
            raise RuntimeError("Browser paused for human takeover")
        url, _ = endpoint(name)
        _, _, state = identity(name)
        handoff_file = RUN / "browser" / f"{name}.handoff.json"
        generation = handoff_file.read_text() if handoff_file.exists() else ""
        socket_dir = RUN / "temp" / ("pilot-ab" if name == "default" else f"ab-{name}")
        socket_dir.mkdir(exist_ok=True)
        receipt = socket_dir / f"{session}.snapshot.json"
        target_file = socket_dir / f"{session}.target"
        context = {"browser": state, "handoff": generation,
                   "target": json.loads(target_file.read_text()).get("targetId") if target_file.exists() else None}
        inspection = (command[0] in {"snapshot", "session"} or
                      (command[0] == "tab" and command[1:2] != ["close"]))
        if not inspection and (not receipt.exists() or json.loads(receipt.read_text()) != context):
            raise RuntimeError("Take a fresh snapshot of the task tab before continuing")
        env = child_environment()
        env["AGENT_BROWSER_SOCKET_DIR"] = str(socket_dir)
        subprocess.run(["npm", "exec", "--offline", "--cache", str(RUN / "cache/pilot-npm"),
                        "--yes", "--package", "agent-browser@0.45.0", "--", "agent-browser",
                        "--session", session, "--cdp", url.rsplit(":", 1)[1], "--pin-tab", *command],
                       cwd=ROOT, env=env, check=True)
        if command[0] == "snapshot" and target_file.exists():
            context["target"] = json.loads(target_file.read_text()).get("targetId")
            save(receipt, context)


def connect(name):
    return status(name)


def doctor(name):
    return status(name)
