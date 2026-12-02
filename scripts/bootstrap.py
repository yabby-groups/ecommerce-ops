"""Install the locked project environment from a system Python >= 3.9."""
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime"
WINDOWS = os.name == "nt"
NODE_VERSION = "24.23.0"
PYTHON_VERSION = "3.14.2"
UV_VERSION = "0.9.16"


def install_archive(url, checksum, destination):
    if destination.is_dir():
        return
    with tempfile.TemporaryDirectory(dir=RUNTIME / "temp") as temp:
        path = Path(temp)
        archive = path / url.rsplit("/", 1)[-1]
        with urlopen(url, timeout=60) as response, archive.open("wb") as output:
            shutil.copyfileobj(response, output)
        actual = hashlib.sha256(archive.read_bytes()).hexdigest()
        if actual != checksum:
            raise RuntimeError(f"Checksum mismatch for {archive.name}")
        extracted = path / "extracted"
        if archive.name.endswith(".zip"):
            import zipfile
            with zipfile.ZipFile(archive) as package:
                package.extractall(extracted)
        else:
            import tarfile
            with tarfile.open(archive) as package:
                # The archive digest is checked against the publisher's manifest.
                if hasattr(tarfile, "data_filter"):
                    package.extractall(extracted, filter="data")
                else:
                    package.extractall(extracted)
        entries = list(extracted.iterdir())
        source = entries[0] if len(entries) == 1 and entries[0].is_dir() else extracted
        source.rename(destination)


def download_text(url):
    with urlopen(url, timeout=30) as response:
        return response.read().decode()


def node_install():
    system = {"Darwin": "darwin", "Linux": "linux", "Windows": "win"}[platform.system()]
    arch = {"aarch64": "arm64", "arm64": "arm64", "amd64": "x64", "x86_64": "x64"}[
        platform.machine().lower()]
    name = f"node-v{NODE_VERSION}-{system}-{arch}"
    destination = RUNTIME / "tools" / name
    binary = destination / ("node.exe" if WINDOWS else "bin/node")
    if not binary.is_file():
        archive = name + (".zip" if WINDOWS else ".tar.gz")
        origin = f"https://nodejs.org/dist/v{NODE_VERSION}/"
        hashes = {name: digest for digest, name in
                  (line.split() for line in download_text(origin + "SHASUMS256.txt").splitlines())}
        install_archive(origin + archive, hashes[archive], destination)
    npm = destination / ("node_modules/npm/bin/npm-cli.js" if WINDOWS else
                         "lib/node_modules/npm/bin/npm-cli.js")
    return binary, npm


def uv_install():
    uv = shutil.which("uv")
    if uv and subprocess.check_output([uv, "--version"], text=True).split()[1] == UV_VERSION:
        return uv
    system = {"Darwin": "apple-darwin", "Linux": "unknown-linux-gnu",
              "Windows": "pc-windows-msvc"}[platform.system()]
    arch = {"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x86_64",
            "amd64": "x86_64"}[platform.machine().lower()]
    name = f"uv-{arch}-{system}"
    directory = RUNTIME / "tools" / name
    path = directory / ("uv.exe" if WINDOWS else "uv")
    if not path.is_file():
        archive = name + (".zip" if WINDOWS else ".tar.gz")
        url = f"https://github.com/astral-sh/uv/releases/download/{UV_VERSION}/{archive}"
        install_archive(url, download_text(url + ".sha256").split()[0], directory)
    return str(path)


def main():
    os.chdir(ROOT)
    for directory in ("tools", "cache", "temp", "logs"):
        (RUNTIME / directory).mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, UV_CACHE_DIR=str(RUNTIME / "cache/uv"),
               UV_PYTHON_INSTALL_DIR=str(RUNTIME / "tools/python"),
               UV_PROJECT_ENVIRONMENT=str(ROOT / ".venv"),
               npm_config_cache=str(RUNTIME / "cache/npm"))
    for key in ("TMP", "TEMP", "TMPDIR"):
        env[key] = str(RUNTIME / "temp")
    uv = uv_install()
    python = PYTHON_VERSION
    if sys.argv[1:] == ["--install-only", "--system-python"]:
        if not (3, 11) <= sys.version_info[:2] < (3, 15):
            raise RuntimeError("System Python is outside the supported project range")
        python = sys.executable
    subprocess.run([uv, "sync", "--locked", "--python", python, "--no-install-project"],
                   env=env, check=True)
    node, npm = node_install()
    if subprocess.check_output([node, "--version"], text=True, env=env).strip() != f"v{NODE_VERSION}":
        raise RuntimeError("Unexpected Node.js version")
    stamp = RUNTIME / "tools/npm-lock"
    digest = hashlib.sha256((ROOT / "package-lock.json").read_bytes()).hexdigest()
    entry = ROOT / "node_modules/chrome-devtools-mcp/out/Default/gen/src/bin/chrome-devtools-mcp.js"
    if not stamp.is_file() or stamp.read_text() != digest or not entry.is_file():
        subprocess.run([node, npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                       env=env, check=True)
        stamp.write_text(digest)
    (RUNTIME / "tools/node-path").write_text(node.relative_to(ROOT).as_posix(), encoding="utf-8")
    if sys.argv[1:] in (["--install-only"], ["--install-only", "--system-python"]):
        return 0
    python = ROOT / (".venv/Scripts/python.exe" if WINDOWS else ".venv/bin/python")
    return subprocess.call([python, "-m", "ecommerce_ops", *(sys.argv[1:] or ["init"])], env=env)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, KeyError, ValueError, subprocess.SubprocessError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        sys.exit(2)
