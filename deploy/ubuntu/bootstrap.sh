#!/usr/bin/env bash
set -euo pipefail
action=--apply
desktop=--install-gnome
remote=()
login=()
usage='Usage: bootstrap.sh [--check|--dry-run|--repair|--resume] [--desktop|--no-desktop] [--remote-desktop|--no-remote-desktop] [--enable-autologin|--disable-autologin]'
for argument in "$@"; do
    case "$argument" in
        --help) printf '%s\n' "$usage"; exit 0 ;;
        --check) action=--check ;;
        --dry-run) action=--plan ;;
        --repair|--resume) action=--resume ;;
        --desktop) desktop=--install-gnome ;;
        --no-desktop) desktop=--existing-desktop ;;
        --remote-desktop|--no-remote-desktop) remote=("$argument") ;;
        --enable-autologin|--disable-autologin) login=("$argument") ;;
        *) printf '%s\n' "$usage" >&2; exit 2 ;;
    esac
done
# Both modes reuse setup.sh. --no-desktop provisions desktop integration only.
exec bash "$(dirname -- "${BASH_SOURCE[0]}")/setup.sh" --mode desktop "$action" \
    "$desktop" --allow-system-chrome --install-operations ${remote[@]+"${remote[@]}"} ${login[@]+"${login[@]}"}
