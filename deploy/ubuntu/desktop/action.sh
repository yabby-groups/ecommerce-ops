#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/../lib/common.sh"
host
[[ $(deployment_mode) == desktop ]] || die 'Desktop deployment is required'
operations="$ROOT/.runtime/operations"
case "${1:-}" in
    start)
        # GNOME may invoke autostart while its Wayland socket is still coming up.
        for ((attempt=0; attempt<30; attempt++)); do
            desktop_environment && break
            sleep 2
        done
        mkdir -p "$ROOT/.runtime/logs"
        bash "$DEPLOY/start.sh" 2>&1 | tee -a "$ROOT/.runtime/logs/desktop-start.log" ;;
    codex)
        if [[ $- != *i* ]]; then
            exec /bin/bash -i "$DEPLOY/desktop/action.sh" codex
        fi
        config="$HOME/.codex/config.toml"
        if [[ ! -f $config ]]; then
            printf 'Create %s with your Codex API provider and model settings.\n' "$config"
            read -r -p 'Press Enter to close.'
            exit 2
        fi
        if env -u CODEX_HOME "$ROOT/.runtime/bin/codex" --no-daemon; then
            exit 0
        else
            status=$?
            read -r -p "Codex exited with status $status. Press Enter to close." || true
            exit "$status"
        fi ;;
    browser) bash "$DEPLOY/lib/native.sh" activate ;;
    status)
        systemctl list-timers --all 'ecommerce-operations-*' --no-pager
        if [[ -e $operations/paused ]]; then
            printf '定时运营已暂停。\n'
        else
            printf '定时运营按上方已启用的排程运行。\n'
        fi
        bash "$DEPLOY/doctor.sh" || true
        if [[ -t 0 ]]; then read -r -p 'Press Enter to close.'; fi ;;
    results)
        xdg-open "$ROOT/workspace"
        if [[ -d $operations ]]; then xdg-open "$operations"; fi ;;
    pause)
        mkdir -p "$operations"
        touch "$operations/paused"
        runtime queue handoff
        printf '已暂停新轮次。在途任务会结束。\n'
        if [[ -t 0 ]]; then read -r -p '按回车关闭。'; fi ;;
    resume)
        desktop_environment || die 'WAITING_FOR_DESKTOP'
        runtime queue release
        runtime queue continue
        rm -f -- "$operations/paused"
        printf '已恢复原有排程。\n'
        if [[ -t 0 ]]; then read -r -p '按回车关闭。'; fi ;;
    *) die 'Invalid shortcut action' ;;
esac
