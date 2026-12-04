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
digest=none
if [[ -s "$brief" ]]; then
    cp -- "$brief" "$run/request.md"
    digest=$(sha256sum < "$run/request.md" | cut -d ' ' -f 1)
    if [[ ! -e "$state/brief-$digest.done" ]] &&
       ! { [[ -f "$state/$mode.done" ]] && [[ $(cat "$state/$mode.done") == "$digest" ]]; }; then
        brief_path=$run/request.md
    else
        rm -- "$run/request.md"
    fi
fi

period_marker="$state/$mode-$period.done"
checkpoint=none
today=$(date +%F)
continuation="$state/$mode-$digest.continue"
waiting="$state/$mode-$digest.waiting"
waiting_result="$waiting.result"
if [[ -f "$continuation" ]]; then
    read -r next_date previous_run previous_digest < "$continuation"
    if [[ "$previous_digest" == "$digest" ]]; then
        if [[ "$next_date" > "$today" ]]; then
            rm -r -- "$run"
            echo "CONTINUE $mode scheduled for $next_date"
            exit 0
        else
            checkpoint="$state/$previous_run/result.md"
        fi
    fi
fi

if ! .venv/bin/python deploy/ubuntu/operations-inputs.py "$mode" > "$run/inputs"; then
    echo "BLOCKED $mode input check failed" >&2
    exit 1
fi
if [[ $checkpoint == none && -f "$waiting" ]]; then
    if cmp -s "$run/inputs" "$waiting"; then
        rm -r -- "$run"
        echo "WAITING_FOR_HUMAN $mode"
        exit 0
    fi
    if [[ -f "$waiting_result" ]]; then
        checkpoint=$(readlink -f "$waiting_result")
    fi
fi
if [[ $checkpoint == none && $brief_path == none ]]; then
    if [[ -e "$period_marker" ]] && cmp -s "$run/inputs" "$(dirname "$(readlink -f "$period_marker")")/inputs"; then
        rm -r -- "$run"
        echo "ALREADY_COMPLETED $mode $period"
        exit 0
    fi
    if [[ ! -s "$run/inputs" ]]; then
        rm -r -- "$run"
        if [[ $mode == on-demand && $digest != none ]]; then
            echo "ALREADY_COMPLETED on-demand brief"
        else
            echo "IDLE $mode $period no_actionable_inputs"
        fi
        exit 0
    fi
fi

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
    "Run $mode $period. Read $run/inputs and $brief_path if supplied. Work only on the listed records or explicit brief, applying .agents/skills/$skill/SKILL.md and any directly relevant business Skill. If $checkpoint is supplied, use that result as the previous checkpoint, keep its task ID, and do only remaining steps. Read only referenced evidence and use Python or SQL for calculations. Local read-only tools only. Do not scan workspace or run logs, delegate simple work, change files or platforms, or contact anyone. First line exactly COMPLETE, CONTINUE, WAITING_FOR_HUMAN, IDLE, or BLOCKED. For CONTINUE put the next execution date alone on line two (YYYY-MM-DD). For human dependencies use WAITING_FOR_HUMAN and describe the human step. Use BLOCKED for run failures. Report task ID, completed work, actual results, evidence, remaining work, owners, next dates and verified reusable lessons where applicable." \
    </dev/null > "$run/events.jsonl" 2> "$run/stderr.log" 9>&-; then
    status=0
    result_status=$(head -n 1 "$run/result.pending" 2>/dev/null || true)
    if [[ $result_status == CONTINUE ]]; then
        next_date=$(sed -n '2p' "$run/result.pending")
        if [[ $next_date =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] &&
           [[ "$(date -d "$next_date" +%F 2>/dev/null)" == "$next_date" ]]; then
            mv -- "$run/result.pending" "$run/result.md"
            printf '%s %s %s\n' "$next_date" "${run##*/}" "$digest" > "$run/continue"
            mv -- "$run/continue" "$continuation"
            rm -f -- "$waiting" "$waiting_result"
        else
            status=1
        fi
    elif [[ $result_status == COMPLETE || $result_status == IDLE || $result_status == WAITING_FOR_HUMAN ]]; then
        mv -- "$run/result.pending" "$run/result.md"
        rm -f -- "$continuation" "$waiting" "$waiting_result"
        if [[ $result_status == WAITING_FOR_HUMAN ]]; then
            cp -- "$run/inputs" "$run/waiting"
            ln -sfn "${run##*/}/result.md" "$waiting_result"
            mv -- "$run/waiting" "$waiting"
        elif [[ $brief_path != none ]]; then
            ln -sfn "${run##*/}/result.md" "$state/brief-$digest.done"
        fi
        if [[ $mode != on-demand && $result_status != WAITING_FOR_HUMAN ]]; then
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
