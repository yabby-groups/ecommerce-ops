#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$root"
session=${1:?Specify a unique name for this task session}
shift
[[ $session =~ ^[a-zA-Z0-9_-]+$ && $# -gt 0 ]] || exit 2
export AGENT_BROWSER_SOCKET_DIR="$root/.runtime/agent-browser/sockets"
install -d -m 700 "$AGENT_BROWSER_SOCKET_DIR"
endpoint=$(.venv/bin/python -c 'from ecommerce_ops.browser import endpoint; print(endpoint()[0])')
exec tools/browser-evaluation/node_modules/.bin/agent-browser \
    --cdp "$endpoint" --pin-tab --session "$session" \
    --action-policy "$root/deploy/ubuntu/agent-browser-read-only.json" \
    --no-auto-dialog --no-webmcp "$@"
