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

HOST_ASSET = "codex-code-mode-host-x86_64-unknown-linux-musl"
HOST_CHECKSUM = "637c7ff464ad1fc2bc5f21cafb4ceef4a638f9d247f762b754d295bb10faa61d"


def release_checksums(version=None):
    release_path = f"tags/rust-v{version}" if version else "latest"
    with urlopen(f"https://api.github.com/repos/openai/codex/releases/{release_path}", timeout=30) as response:
        release = json.load(response)
    tag = re.fullmatch(r"rust-v(\d+\.\d+\.\d+)", release["tag_name"])
    digests = {asset["name"]: asset.get("digest") or "" for asset in release["assets"]}
    checksums = [re.fullmatch(r"sha256:([0-9a-f]{64})", digests.get(f"{name}.tar.gz", ""))
                 for name in (ASSET, HOST_ASSET)]
    if not tag or not all(checksums):
        raise ValueError("Official release is missing the CLI or execution host archive SHA-256")
    return tag[1], checksums[0][1], checksums[1][1]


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
        existing = None
        if not args.latest and link.is_file():
            existing = link.resolve()
            version_output = subprocess.check_output([existing, "--version"], text=True).strip()
            if (existing.parent / "codex-code-mode-host").is_file():
                print(version_output)
                return
            version_match = re.fullmatch(r"codex-cli (\d+\.\d+\.\d+)", version_output)
            if not version_match:
                raise ValueError(f"Unexpected Codex version: {version_output}")
        else:
            version_match = None

        current = version_match[1] if version_match else VERSION
        if args.latest or current != VERSION:
            version, checksum, host_checksum = release_checksums(None if args.latest else current)
        else:
            version, checksum, host_checksum = VERSION, CHECKSUM, HOST_CHECKSUM
        directory = RUNTIME / "tools" / f"codex-{version}"
        executable = existing or directory / ASSET
        for folder in (directory.parent, RUNTIME / "temp", link.parent):
            folder.mkdir(parents=True, exist_ok=True)
        release = f"{REPO}/releases/download/rust-v{version}"
        if existing is None:
            install_archive(f"{release}/{ASSET}.tar.gz", checksum, directory)
        host_directory = RUNTIME / "tools" / f"codex-code-mode-host-{version}"
        install_archive(f"{release}/{HOST_ASSET}.tar.gz", host_checksum, host_directory)
        host_binary = host_directory / HOST_ASSET
        if not host_binary.is_file():
            raise ValueError("Official execution host archive is missing its executable")
        host_link = executable.parent / "codex-code-mode-host"
        if not host_link.exists():
            host_link.symlink_to(host_binary)
        if existing is not None:
            print(version_output)
            return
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
