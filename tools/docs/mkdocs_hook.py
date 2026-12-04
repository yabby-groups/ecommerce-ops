"""Copy the pinned Mermaid browser bundle into the static build."""

from pathlib import Path
from shutil import copy2


def on_post_build(config):
    source = Path(__file__).parent / "node_modules" / "mermaid"
    target = Path(config.site_dir) / "assets" / "vendor"
    target.mkdir(parents=True, exist_ok=True)
    copy2(source / "dist" / "mermaid.min.js", target)
    copy2(source / "THIRD_PARTY_NOTICES", target / "mermaid-THIRD_PARTY_NOTICES")
