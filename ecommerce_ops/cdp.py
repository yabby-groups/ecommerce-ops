import subprocess

from .local import ROOT, RUN, child_environment


def node():
    return ROOT / (RUN / "tools/node-path").read_text(encoding="utf-8").strip()


def close_browser(url):
    script = """
const info = await (await fetch(process.argv[1] + '/json/version')).json();
const ws = new WebSocket(info.webSocketDebuggerUrl);
ws.onopen = () => ws.send(JSON.stringify({id: 1, method: 'Browser.close'}));
ws.onmessage = e => { if (JSON.parse(e.data).id === 1) ws.close(); };
ws.onerror = () => { process.exitCode = 1; };
"""
    subprocess.run([node(), "--input-type=module", "-e", script, url],
                   env=child_environment(), check=True, timeout=10)
