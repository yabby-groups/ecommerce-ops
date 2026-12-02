#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
owned_units
case "${1:-}" in
    '') sudo systemctl stop ecommerce-scheduler.service ;;
    --all) sudo systemctl stop ecommerce-scheduler.service ecommerce-browser.service ecommerce-desktop.service ;;
    *) die 'Usage: stop.sh [--all]' ;;
esac
