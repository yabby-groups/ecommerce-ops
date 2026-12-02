#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
bash "$DEPLOY/status.sh"
fail=0
for unit in ecommerce-desktop.service ecommerce-browser.service ecommerce-scheduler.service ecommerce-backup.timer; do
    if systemctl is-active --quiet "$unit"; then
        printf 'PASS %s\n' "$unit"
    else
        printf 'BLOCKED %s\n' "$unit"
        fail=2
    fi
done
listeners=$(ss -H -ltn 'sport = :5919' | awk '{print $4}')
if [[ -n $listeners ]] && ! printf '%s\n' "$listeners" | grep -qEv '^(127\.0\.0\.1|\[::1\]):5919$'; then
    printf 'PASS VNC loopback\n'
else
    printf 'FAIL VNC listener missing or not confined to loopback\n'
    fail=2
fi
if "$PY" -c 'from ecommerce_ops import browser; browser.endpoint()'; then
    printf 'PASS owned Chrome DevTools loopback\n'
else
    printf 'BLOCKED Chrome DevTools\n'
    fail=2
fi
if ! bash "$DEPLOY/agent.sh" login status >/dev/null 2>&1; then
    printf 'BLOCKED Codex login\n'
    fail=2
fi
printf 'UNKNOWN Actual Codex MCP use, remote human handoff and reboot until measured\n'
exit "$fail"
