#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
mode=$(deployment_mode)
[[ $mode != server ]] || owned_units
[[ ${1:-} == --apply && $# == 2 ]] || die 'Usage: upgrade.sh --apply <reviewed-local-revision>'
[[ -z $(git status --porcelain) ]] || die 'Commit or save checkout changes before upgrading'
revision=$(git rev-parse --verify --end-of-options "$2^{commit}")
previous=$(git rev-parse HEAD)
runtime queue pause
bash "$DEPLOY/stop.sh" --all
runtime queue list
if [[ $mode == server ]]; then
    sudo systemctl start ecommerce-backup.service
else
    runtime backup
fi
printf '%s %s\n' "$previous" "$revision" > "$STATE/upgrade-revisions"
if [[ $previous != "$revision" ]]; then
    git switch --detach "$revision"
fi
bash "$DEPLOY/setup.sh" --mode "$mode" --apply
printf 'Queue remains paused. Verify the new deployment and run queue continue explicitly.\n'
