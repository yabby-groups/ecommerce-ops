#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
host

case "${1:-}" in
    start)
        mkdir -p "$ROOT/.runtime/locks"
        exec 8>"$ROOT/.runtime/locks/desktop-lifecycle"
        flock -n 8 || die 'Desktop lifecycle operation in progress'
        [[ $(deployment_mode) == desktop ]] || die 'Desktop deployment is required'
        desktop_environment || die 'WAITING_FOR_DESKTOP: run start.sh from the active local desktop'
        timeout 5 dbus-send --session --print-reply --dest=org.freedesktop.DBus / org.freedesktop.DBus.ListNames >/dev/null ||
            die 'WAITING_FOR_DESKTOP: session bus unavailable'
        if [[ -f $STATE/desktop-sharing && ${XDG_CURRENT_DESKTOP:-} == *GNOME* ]]; then
            source "$DEPLOY/lib/gnome.sh"
            desktop_preferences "$(cat "$STATE/desktop-sharing")"
        fi
        mkdir -p "$STATE/desktop-config" "$STATE/desktop-data"
        browser_unit=$(desktop_unit browser)
        worker_unit=$(desktop_unit scheduler)
        broker_unit=$(desktop_unit broker)
        if ! systemctl --user is-active --quiet "$browser_unit.service"; then
            runtime check-profile-idle
            systemd-run --user --collect --unit="$browser_unit" \
                --property=Restart=on-failure --property=RestartSec=10 \
                --property=StartLimitIntervalSec=10min --property=StartLimitBurst=5 \
                --property=KillMode=mixed --property=TimeoutStopSec=25 \
                --property=PartOf=graphical-session.target --property=UMask=0077 \
                --working-directory="$ROOT" --setenv="XDG_SESSION_ID=$SESSION_ID" \
                --setenv="ECOMMERCE_OPS_DESKTOP=$SESSION_TYPE" \
                --setenv="XDG_CONFIG_HOME=$STATE/desktop-config" --setenv="XDG_DATA_HOME=$STATE/desktop-data" \
                --setenv="DISPLAY=${DISPLAY:-}" --setenv="WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-}" \
                --setenv="XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}" \
                --setenv="XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR" --setenv="DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS" \
                "$PY" -m ecommerce_ops.host browser-service
        fi
        timeout 45 bash -c 'until "$1" -c "from ecommerce_ops import browser; browser.endpoint()" 2>/dev/null; do sleep 1; done' _ "$PY" ||
            die 'Desktop Chrome startup failed. Inspect the project Chrome log and desktop service journal.'
        if ! systemctl --user is-active --quiet "$broker_unit.service"; then
            systemd-run --user --collect --unit="$broker_unit" \
                --property="PartOf=$browser_unit.service" --property=Restart=on-failure --property=RestartSec=5 \
                --property=UMask=0077 --working-directory="$ROOT" \
                --setenv="ECOMMERCE_OPS_DESKTOP=$SESSION_TYPE" --setenv="XDG_SESSION_ID=$SESSION_ID" \
                "$PY" -m ecommerce_ops.broker serve
        fi
        if ! systemctl --user is-active --quiet "$worker_unit.service"; then
            systemd-run --user --collect --unit="$worker_unit" \
                --property="PartOf=$browser_unit.service" --property=Restart=on-failure --property=RestartSec=15 \
                --property=StartLimitIntervalSec=10min --property=StartLimitBurst=5 \
                --property=KillMode=mixed --property=TimeoutStopSec=45 --property=UMask=0077 \
                --property="EnvironmentFile=-$STATE/host.env" --working-directory="$ROOT" \
                --setenv="ECOMMERCE_OPS_DESKTOP=$SESSION_TYPE" --setenv="XDG_SESSION_ID=$SESSION_ID" \
                "$PY" -m ecommerce_ops.host worker
        fi
        backup_unit=$(desktop_unit backup)
        if ! systemctl --user is-active --quiet "$backup_unit.timer"; then
            systemd-run --user --collect --unit="$backup_unit" --on-calendar=daily \
                --timer-property=Persistent=true --timer-property="PartOf=$browser_unit.service" \
                --property=UMask=0077 --property="EnvironmentFile=-$STATE/host.env" \
                --working-directory="$ROOT" "$PY" -m ecommerce_ops.host backup
        fi
        if [[ -f $STATE/desktop-sharing ]]; then
            printf '%s\n' complete > "$STATE/stage"
        fi ;;
    activate)
        desktop_environment || die 'WAITING_FOR_DESKTOP'
        if ! systemctl --user is-active --quiet "$(desktop_unit browser).service"; then
            bash "$DEPLOY/start.sh"
        fi
        runtime activate-browser ;;
    session-active)
        graphical_session && [[ $SESSION_ID == "${XDG_SESSION_ID:-}" ]] &&
            [[ $(loginctl show-session "$SESSION_ID" -p LockedHint --value) == no ]] ;;
    session-alive)
        [[ -n ${XDG_SESSION_ID:-} ]] &&
            [[ $(loginctl show-session "$XDG_SESSION_ID" -p User --value 2>/dev/null) == "$(id -u)" ]] &&
            [[ $(loginctl show-session "$XDG_SESSION_ID" -p State --value 2>/dev/null) =~ ^(active|online)$ ]] ;;
    *) die 'Invalid Desktop lifecycle action' ;;
esac
