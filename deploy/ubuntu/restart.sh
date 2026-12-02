#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
owned_units
case "${1:-}" in
    '') sudo systemctl restart ecommerce-scheduler.service ;;
    --all) bash "$DEPLOY/stop.sh" --all; bash "$DEPLOY/start.sh" ;;
    *) die 'Usage: restart.sh [--all]' ;;
esac
