#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
[[ $(deployment_mode) == desktop ]] || die 'Desktop deployment is required'
[[ $# == 0 ]] || die 'Usage: acceptance-desktop.sh'
desktop_environment || die 'WAITING_FOR_DESKTOP: run from the session under test'
mkdir -p "$ROOT/.runtime/logs"
report="$ROOT/.runtime/logs/desktop-acceptance-$SESSION_TYPE.txt"
{
    printf 'Commit %s, session %s, time %s\n' "$(git rev-parse HEAD)" "$SESSION_TYPE" "$(date -Is)"
    result=0
    bash "$DEPLOY/doctor.sh" desktop || result=$?
    printf 'UNKNOWN clean installation, repeat deployment and preload Chrome reuse until compared with pre-install evidence\n'
    printf 'UNKNOWN visible window, local and remote handoff, live Codex MCP, logout, login and reboot until witnessed\n'
    printf 'Complete the manual checks in docs/ubuntu-desktop-deployment.md\n'
    exit "$result"
} | tee "$report"
