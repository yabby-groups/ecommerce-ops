#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
owned_units
[[ ${1:-} == --test-profile && $# == 1 ]] || die 'Run acceptance.sh --test-profile on a fresh acceptance checkout. It restarts shared Chrome and edits a loopback fixture.'
bash "$DEPLOY/doctor.sh"
runtime queue handoff
bash "$DEPLOY/stop.sh"
runtime queue release
# Retain the dispatch pause until an operator has recorded the visual checks.
timeout 120 "$PY" -m scripts.smoke --probe
bash "$DEPLOY/start.sh"
printf 'Run the separate broker fixture suite and complete the remote, Codex and reboot checks in docs/ubuntu-acceptance.md\n'
