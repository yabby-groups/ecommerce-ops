#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."

mode=${1:-daily}
case "$mode" in
    daily|weekly|on-demand) ;;
    *) printf 'Usage: %s daily|weekly|on-demand\n' "$0" >&2; exit 2 ;;
esac

state=.runtime/operations
mkdir -p "$state"
exec 9>"$state/run.lock"
if ! flock -n 9; then
    echo "BUSY"
    exit 0
fi
if [[ -e "$state/paused" ]]; then
    echo "PAUSED"
    exit 0
fi

request="workspace/tasks/operations-$mode.md"
if [[ ! -s "$request" ]]; then
    echo "IDLE $mode"
    exit 0
fi

run=$(mktemp -d "$state/$mode.XXXXXXXX")
trap 'if [[ ! -e "$run/started" ]]; then rm -rf -- "$run"; fi' EXIT
cp -- "$request" "$run/request.md"
sha256sum < "$run/request.md" | cut -d ' ' -f 1 > "$run/digest"
if cmp -s "$run/digest" "$state/$mode.done"; then
    echo "UNCHANGED $mode"
    exit 0
fi

date -u +%FT%TZ > "$run/started"
codex=.runtime/bin/codex
# Use the operator's Bash startup environment, as the desktop launcher does.
if timeout --kill-after=10s 10m bash -ic 'exec "$@"' operations-codex \
    "$codex" -a never exec --sandbox read-only --ephemeral --json \
    --output-last-message "$run/result.md" -- \
    "Follow the project Skill for $mode operations. Use the prepared brief on stdin and its cited local evidence. Produce an operations plan, review, or local draft in your final response. Leave outbound actions and changes to business records for the interactive workflow." \
    < "$run/request.md" > "$run/events.jsonl" 2> "$run/stderr.log" 9>&-; then
    status=0
    if [[ -s "$run/result.md" ]]; then
        cp -- "$run/digest" "$run/done"
        mv -- "$run/done" "$state/$mode.done"
    else
        status=1
    fi
else
    status=$?
fi
date -u +%FT%TZ > "$run/finished"
printf '%s\n' "$status" > "$run/status"
printf '%s exit=%s %s\n' "$mode" "$status" "$run"
exit "$status"
