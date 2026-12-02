#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname -- "${BASH_SOURCE[0]}")/../.."
exec .venv/bin/python -m ecommerce_ops browser migrate plan --source "$1" --mode "$2"
