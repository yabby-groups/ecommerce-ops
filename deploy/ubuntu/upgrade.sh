#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
host
mode=$(deployment_mode)
[[ $mode != server ]] || owned_units
[[ ${1:-} == --apply && $# == 2 ]] || die 'Usage: upgrade.sh --apply <reviewed-local-revision>'
[[ -z $(git status --porcelain) ]] || die 'Commit or save checkout changes before upgrading'
revision=$(git rev-parse --verify --end-of-options "$2^{commit}")
previous=$(git rev-parse HEAD)
operations="$ROOT/.runtime/operations"
mkdir -p "$operations"
touch "$operations/paused"
exec 7>"$operations/run.lock"
flock -w 670 7 || die 'An operations round is still running'
setup_args=(--mode "$mode" --apply)
if [[ -f /etc/systemd/system/ecommerce-operations@.service ]] &&
    [[ $(head -n 1 /etc/systemd/system/ecommerce-operations@.service) == "# ecommerce-ops $ROOT" ]] &&
    git cat-file -e "$revision:deploy/ubuntu/install-operations.sh"; then
    setup_args+=(--install-operations)
fi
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
bash "$DEPLOY/setup.sh" "${setup_args[@]}" 7>&-
printf 'Operations remain paused. Verify deployment before resuming schedules and the legacy queue.\n'
