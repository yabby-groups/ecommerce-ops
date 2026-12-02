#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
if [[ $(deployment_mode) == desktop ]]; then
    exec bash "$DEPLOY/doctor.sh" desktop
fi
owned_units
printf '%s\n' "$PRETTY_NAME" "$ROOT"
git rev-parse HEAD
if [[ -x $ROOT/.runtime/bin/codex ]]; then
    bash "$DEPLOY/agent.sh" --version
fi
for unit in "${UNITS[@]}"; do
    systemctl show "$unit" -p Id -p ActiveState -p SubState -p Result
done
runtime status
