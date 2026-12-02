#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
owned_units
sudo systemctl start ecommerce-desktop.service ecommerce-browser.service ecommerce-scheduler.service
