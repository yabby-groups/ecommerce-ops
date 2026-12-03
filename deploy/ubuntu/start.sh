#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
if [[ $(deployment_mode) == desktop ]]; then
    exec bash "$DEPLOY/lib/native.sh" start
fi
owned_units
sudo systemctl start ecommerce-desktop.service ecommerce-browser.service ecommerce-broker.service ecommerce-scheduler.service
