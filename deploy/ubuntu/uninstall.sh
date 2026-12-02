#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
owned_units
[[ ${1:-} == --apply && $# == 1 ]] || die 'Use uninstall.sh --apply to remove this checkout’s registered units'
for unit in "${UNITS[@]}"; do
    if [[ -f /etc/systemd/system/$unit ]]; then
        sudo systemctl disable --now "$unit"
        sudo rm -- "/etc/systemd/system/$unit"
    fi
done
sudo systemctl daemon-reload
