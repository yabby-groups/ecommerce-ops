"""Install an official Linux Codex release using the shared archive installer."""
import argparse
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from bootstrap import RUNTIME, install_archive

VERSION = "0.173.0"
CHECKSUM = "9f2e6e3cc1979d74c262aab702db9c1140d3c7480594e7bc02955544ccd24619"
ASSET = "codex-x86_64-unknown-linux-musl"
REPO = "https://github.com/openai/codex"


def latest_release():
    with urlopen("https://api.github.com/repos/openai/codex/releases/latest", timeout=30) as response:
        release = json.load(response)
    version = re.fullmatch(r"rust-v(\d+\.\d+\.\d+)", release["tag_name"])
    for asset in release["assets"]:
        if asset["name"] == f"{ASSET}.tar.gz":
            digest = re.fullmatch(r"sha256:([0-9a-f]{64})", asset.get("digest") or "")
            if version and digest:
                return version[1], digest[1]
    raise ValueError("Official stable release is missing a version or archive SHA-256")


@contextmanager
def install_lock():
    directory = RUNTIME / "locks"
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "codex-install").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--latest", action="store_true", help="install the latest official stable release")
    args = parser.parse_args()
    link = RUNTIME / "bin/codex"
    with install_lock():
        if not args.latest and link.is_file():
            subprocess.run([link, "--version"], check=True)
            return
        version, checksum = latest_release() if args.latest else (VERSION, CHECKSUM)
        directory = RUNTIME / "tools" / f"codex-{version}"
        executable = directory / ASSET
        for folder in (directory.parent, RUNTIME / "temp", link.parent):
            folder.mkdir(parents=True, exist_ok=True)
        install_archive(f"{REPO}/releases/download/rust-v{version}/{ASSET}.tar.gz", checksum, directory)
        installed = subprocess.check_output([executable, "--version"], text=True).strip()
        if installed != f"codex-cli {version}":
            raise ValueError(f"Unexpected Codex version: {installed}")
        temporary = link.with_name("codex.new")
        temporary.unlink(missing_ok=True)
        temporary.symlink_to(Path("../tools") / directory.name / ASSET)
        temporary.replace(link)
        print(installed)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Codex installation failed: {exc}") from exc
