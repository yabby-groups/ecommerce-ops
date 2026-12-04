"""Copy the pinned Mermaid browser bundle into the static build."""

import json
from pathlib import Path
from shutil import copy2

from mkdocs.exceptions import PluginError


def on_post_build(config):
    source = Path(__file__).parent / "node_modules" / "mermaid"
    target = Path(config.site_dir) / "assets" / "vendor"
    target.mkdir(parents=True, exist_ok=True)
    copy2(source / "dist" / "mermaid.min.js", target)
    copy2(source / "THIRD_PARTY_NOTICES", target / "mermaid-THIRD_PARTY_NOTICES")
    (Path(config.site_dir).parent / "sources.json").write_text(json.dumps(sources))


def on_files(files, config):
    global sources
    allowed = set(Path(__file__).with_name("public-files.txt").read_text().splitlines())
    missing = allowed - {file.src_uri for file in files}
    if missing:
        raise PluginError(f"Missing reviewed public files: {sorted(missing)}")
    for file in list(files):
        if Path(file.src_dir).resolve() == Path(config.docs_dir).resolve() and file.src_uri not in allowed:
            files.remove(file)
    sources = {page.url: page.src_uri for page in files.documentation_pages()}
    return files
