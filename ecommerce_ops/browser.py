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

from .local import RUN, child_environment, lock, now, save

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
    return options + ["about:blank"]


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
        with (RUN / "logs" / f"chrome-{name}.log").open("ab") as log:
            options = ({"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
                       if os.name == "nt" else {"start_new_session": True})
            child = subprocess.Popen(arguments(binary, profile), stdin=subprocess.DEVNULL,
                                     stdout=log, stderr=log, env=child_environment(), **options)
        process = psutil.Process(child.pid)
    save(state_file, {"pid": process.pid, "created": process.create_time()})
    until = time.monotonic() + 12
    while True:
        try:
            return status(name)
        except (OSError, RuntimeError, ValueError, psutil.Error, IndexError) as exc:
            if not process.is_running() or time.monotonic() >= until:
                raise RuntimeError(f"Chrome DevTools unavailable: {exc}") from exc
            time.sleep(0.3)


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


def write_handoff(name, paused):
    with lock(f"browser-{name}"):
        paths(name)
        save(RUN / "browser" / f"{name}.handoff.json",
             {"paused": paused, "changed": now(), "fresh_snapshot_required": True})


def paused(name):
    paths(name)
    path = RUN / "browser" / f"{name}.handoff.json"
    return path.is_file() and json.loads(path.read_text(encoding="utf-8"))["paused"]


def status(name):
    url, version = endpoint(name)
    return {"profile": name, "url": url, "version": version, "paused": paused(name)}


def connect(name):
    return status(name)


def doctor(name):
    return status(name)
