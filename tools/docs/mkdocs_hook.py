"""Copy the pinned Mermaid browser bundle into the static build."""

import json
from pathlib import Path
from shutil import copy2


def on_post_build(config):
    source = Path(__file__).parent / "node_modules" / "mermaid"
    target = Path(config.site_dir) / "assets" / "vendor"
    target.mkdir(parents=True, exist_ok=True)
    copy2(source / "dist" / "mermaid.min.js", target)
    copy2(source / "THIRD_PARTY_NOTICES", target / "mermaid-THIRD_PARTY_NOTICES")
    (Path(config.site_dir).parent / "sources.json").write_text(json.dumps(sources))


def on_files(files, config):
    global sources
    sources = {page.url: page.src_uri for page in files.documentation_pages()}
    return files
