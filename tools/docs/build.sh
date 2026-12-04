#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export UV_CACHE_DIR="$PWD/.runtime/docs-uv-cache"
export npm_config_cache="$PWD/.runtime/docs-npm-cache"
export TMPDIR="$PWD/.runtime/docs-tmp"
mkdir -p "$TMPDIR"

uv venv --allow-existing .runtime/docs-venv
uv pip sync --python .runtime/docs-venv/bin/python tools/docs/requirements.txt
npm ci --prefix tools/docs
.runtime/docs-venv/bin/mkdocs build --strict
node tools/docs/export.mjs
.runtime/docs-venv/bin/python tools/docs/check.py
.runtime/docs-venv/bin/python tools/docs/check_public.py
