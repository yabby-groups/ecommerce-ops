#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
node="$root/$(cat "$root/.runtime/tools/node-path")"
export PATH="$(dirname "$node"):$PATH"
export npm_config_cache="$root/.runtime/cache/npm"
npm ci --prefix "$root/tools/browser-evaluation" --ignore-scripts --no-audit --no-fund
test "$("$root/tools/browser-evaluation/node_modules/.bin/agent-browser" --version)" = 'agent-browser 0.45.0'
