#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
export CODEX_HOME="$STATE/codex"
mkdir -p "$CODEX_HOME"
exec "$ROOT/.runtime/bin/codex" "$@"
