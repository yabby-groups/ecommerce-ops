#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
owned_units
[[ ${1:-} == --apply && $# == 2 ]] || die 'Usage: upgrade.sh --apply <reviewed-local-revision>'
[[ -z $(git status --porcelain) ]] || die 'Commit or save checkout changes before upgrading'
revision=$(git rev-parse --verify --end-of-options "$2^{commit}")
previous=$(git rev-parse HEAD)
runtime queue pause
bash "$DEPLOY/stop.sh"
runtime queue list
sudo systemctl start ecommerce-backup.service
printf '%s %s\n' "$previous" "$revision" > "$STATE/upgrade-revisions"
if [[ $previous != "$revision" ]]; then
    git switch --detach "$revision"
fi
bash "$DEPLOY/setup.sh" --apply
printf 'Queue remains paused. Verify the new deployment and run queue continue explicitly.\n'
