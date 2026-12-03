#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
[[ ${1:-} == --apply && $# == 1 ]] || die 'Usage: install-operations.sh --apply'
UNITS=(ecommerce-operations@.service ecommerce-operations-daily.timer ecommerce-operations-weekly.timer)
owned_units
for unit in "${UNITS[@]}"; do
    target="/etc/systemd/system/$unit"
    if [[ -e $target || -L $target ]]; then
        [[ ! -L $target && $(head -n 1 "$target") == "# ecommerce-ops $ROOT" ]] ||
            die "Unit belongs to another installation: $unit"
    fi
done
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
for unit in "${UNITS[@]}"; do
    {
        printf '# ecommerce-ops %s\n' "$ROOT"
        sed -e "s|@ROOT@|$ROOT|g" -e "s|@USER@|$(id -un)|g" "$DEPLOY/services/$unit"
    } > "$stage/$unit"
done
systemd-analyze verify "${UNITS[@]/#/$stage/}"
for unit in "${UNITS[@]}"; do
    sudo install -o root -g root -m 0644 "$stage/$unit" "/etc/systemd/system/$unit"
done
sudo systemctl daemon-reload
printf '%s\n' 'Enable the daily and weekly timers when ready. See docs/continuous-operations.md.'
