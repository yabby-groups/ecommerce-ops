#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
DEPLOY="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
ROOT="$(cd -- "$DEPLOY/../.." && pwd -P)"
cd "$ROOT"
STATE="$ROOT/.runtime/host"
PY="$ROOT/.venv/bin/python"
UNITS=(ecommerce-desktop.service ecommerce-browser.service ecommerce-scheduler.service ecommerce-backup.service ecommerce-backup.timer)
die() { printf 'BLOCKED %s\n' "$*" >&2; exit 2; }
host() {
    [[ $(uname -s) == Linux && -r /etc/os-release ]] || die 'Requires Ubuntu 26.04 LTS'
    source /etc/os-release
    [[ $ID == ubuntu && $VERSION_ID == 26.04 ]] || die 'Requires Ubuntu 26.04 LTS'
    [[ $(dpkg --print-architecture) == amd64 ]] || die 'Google Chrome Stable deployment is currently limited to verified Linux amd64 distribution'
    [[ -d /run/systemd/system ]] || die 'systemd is not running as the system manager'
    [[ $EUID != 0 ]] || die 'Run as the ordinary operations user with sudo access'
    [[ $ROOT =~ ^/[a-zA-Z0-9_./-]+$ && $(id -un) =~ ^[a-z_][a-z0-9_-]*$ ]] ||
        die 'Use an ordinary service username and a checkout path without spaces or systemd specifiers'
}
owned_units() {
    local unit path
    for unit in "${UNITS[@]}"; do
        path=$(systemctl show "$unit" -p FragmentPath --value)
        if [[ -n $path ]]; then
            [[ $path == "/etc/systemd/system/$unit" ]] &&
                [[ $(head -n 1 "$path") == "# ecommerce-ops $ROOT" ]] ||
                die "Unit belongs to another installation: $unit"
        fi
    done
}
runtime() {
    [[ -x $PY ]] || die 'Project runtime unavailable. Run setup.sh'
    "$PY" -m ecommerce_ops.host "$@"
}
