#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
if [[ $(deployment_mode) == desktop ]]; then
    case "${1:-}" in
        '') desktop_stop scheduler ;;
        --all) desktop_stop scheduler backup broker browser ;;
        *) die 'Usage: stop.sh [--all]' ;;
    esac
    exit 0
fi
owned_units
case "${1:-}" in
    '') sudo systemctl stop ecommerce-scheduler.service ;;
    --all) sudo systemctl stop ecommerce-scheduler.service ecommerce-broker.service ecommerce-browser.service ecommerce-desktop.service ;;
    *) die 'Usage: stop.sh [--all]' ;;
esac
