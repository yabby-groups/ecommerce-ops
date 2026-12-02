"""Install the checksum-pinned official Linux release using the shared archive installer."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from bootstrap import RUNTIME, install_archive

VERSION = "0.173.0"
ASSET = "codex-x86_64-unknown-linux-musl"
directory = RUNTIME / "tools" / f"codex-{VERSION}"
install_archive(
    f"https://github.com/openai/codex/releases/download/rust-v{VERSION}/{ASSET}.tar.gz",
    "9f2e6e3cc1979d74c262aab702db9c1140d3c7480594e7bc02955544ccd24619",
    directory,
)
executable = directory / ASSET
if not executable.is_file():
    raise SystemExit("BLOCKED official Codex archive has no expected executable")
link = RUNTIME / "bin/codex"
temporary = link.with_name("codex.new")
temporary.unlink(missing_ok=True)
temporary.symlink_to(Path("../tools") / directory.name / ASSET)
temporary.replace(link)
