#!/usr/bin/env bash
source "$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/lib/common.sh"
host
exec python3 "$DEPLOY/lib/install-codex.py" --latest "$@"
