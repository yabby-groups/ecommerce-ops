#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."

mode=${1:-daily}
case "$mode" in
    daily|weekly|on-demand) ;;
    *) printf 'Usage: %s daily|weekly|on-demand\n' "$0" >&2; exit 2 ;;
esac

state=.runtime/operations
mkdir -p "$state"
exec 9>"$state/run.lock"
if ! flock -n 9; then
    echo "BUSY"
    exit 75
fi
if [[ -e "$state/paused" ]]; then
    echo "PAUSED"
    exit 0
fi

skill=daily-operations
case "$mode" in
    daily) period=$(date +%F) ;;
    weekly) period=$(date +%G-W%V); skill=weekly-review ;;
    on-demand) period=manual ;;
esac

brief="workspace/tasks/operations-$mode.md"
run=$(mktemp -d "$state/$mode.XXXXXXXX")
date -u +%FT%TZ > "$run/started"
brief_path=none
if [[ -s "$brief" ]]; then
    cp -- "$brief" "$run/request.md"
    digest=$(sha256sum < "$run/request.md" | cut -d ' ' -f 1)
    if [[ ! -e "$state/brief-$digest.done" ]] &&
       ! { [[ -f "$state/$mode.done" ]] && [[ $(cat "$state/$mode.done") == "$digest" ]]; }; then
        brief_path=$run/request.md
    elif [[ $mode == on-demand ]]; then
        rm -r -- "$run"
        echo "ALREADY_COMPLETED on-demand brief"
        exit 0
    else
        rm -- "$run/request.md"
    fi
fi

period_marker="$state/$mode-$period.done"
if [[ $mode != on-demand && -e "$period_marker" && $brief_path == none ]]; then
    rm -r -- "$run"
    echo "ALREADY_COMPLETED $mode $period"
    exit 0
fi

# A presence check only. The Skill decides whether records are actionable.
inputs=$(.venv/bin/python - <<'PYTHON'
from pathlib import Path
from sqlite3 import connect

company = Path("workspace/company.md")
if company.is_file() and company.stat().st_size:
    print(company)
for folder in ("tasks", "products", "reports", "stores", "assets"):
    if any(p.is_file() and p.stat().st_size and not p.name.startswith("operations-")
           for p in (Path("workspace") / folder).rglob("*")):
        print(f"workspace/{folder}")
database = Path(".runtime/database/operations.sqlite3")
if database.is_file():
    with connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table in ("product_master", "stores", "leads", "followups", "inquiries",
                      "orders", "daily_metrics", "operation_tasks"):
            if table in tables and db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                print(table)
PYTHON
)
if [[ -z "$inputs" && $brief_path == none ]]; then
    rm -r -- "$run"
    echo "IDLE $mode $period no_company_or_business_inputs"
    exit 0
fi

printf '%s\n' "$inputs" > "$run/inputs"
codex="$PWD/.runtime/bin/codex"
if [[ ! -x "$(dirname "$(readlink -f "$codex")")/codex-code-mode-host" ]]; then
    printf 'BLOCKED Codex execution host is missing. Run Ubuntu setup to install the matching release component.\n' >&2
    printf '1\n' > "$run/status"
    exit 1
fi
# Use the operator's Bash startup environment, as the desktop launcher does.
if timeout --kill-after=10s 10m bash -ic 'exec env -u CODEX_HOME "$@"' operations-codex \
    "$codex" -a never exec --sandbox read-only --ephemeral --json \
    -c 'mcp_servers.ecommerce_ops_chrome={command="/usr/bin/false",enabled=false}' \
    --output-last-message "$run/result.pending" -- \
    "Run project Skill $skill for $mode $period. Read confirmed company goals in workspace/company.md and the operator brief if present. Without a confirmed goal or a scoped operator request, return IDLE and identify the missing input. Never select historical examples as work. Read actual company data, SQLite read-only, and the most recent published .runtime/operations/*/result.md for task checkpoints. Read optional one-time operator brief at $brief_path when present. Base decisions on due dates, cadence, changed evidence and pending task IDs. Start the final response with a line containing exactly COMPLETE, IDLE, or BLOCKED. Use BLOCKED if the required inputs or Skill cannot be read. Use IDLE if nothing is actionable and provide the reason. Otherwise return sourced work, checkpoints, pending human items, owners, dates and verified lessons. Keep existing task IDs. Background scope is local read-only analysis and drafts through this output. Do not use external tools or modify files, business records or platforms." \
    </dev/null > "$run/events.jsonl" 2> "$run/stderr.log" 9>&-; then
    status=0
    if [[ -s "$run/result.pending" ]] && head -n 1 "$run/result.pending" | grep -qxE "COMPLETE|IDLE"; then
        mv -- "$run/result.pending" "$run/result.md"
        if [[ $brief_path != none ]]; then
            ln -sfn "${run##*/}/result.md" "$state/brief-$digest.done"
        fi
        if [[ $mode != on-demand ]]; then
            ln -sfn "${run##*/}/result.md" "$period_marker"
        fi
    else
        status=1
    fi
else
    status=$?
fi
date -u +%FT%TZ > "$run/finished"
printf '%s\n' "$status" > "$run/status"
printf '%s exit=%s %s\n' "$mode" "$status" "$run"
exit "$status"
