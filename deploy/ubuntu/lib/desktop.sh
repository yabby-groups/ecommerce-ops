#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
export DISPLAY=:19 XAUTHORITY="$STATE/Xauthority"
export XDG_CONFIG_HOME="$STATE/desktop-config" XDG_DATA_HOME="$STATE/desktop-data" XDG_CACHE_HOME="$ROOT/.runtime/cache"
export GTK_IM_MODULE=ibus QT_IM_MODULE=ibus XMODIFIERS=@im=ibus
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"
touch "$XAUTHORITY"
xauth -f "$XAUTHORITY" add "$DISPLAY" . "$(mcookie)"
Xtigervnc "$DISPLAY" -localhost yes -nolisten tcp -rfbport 5919 -SecurityTypes VncAuth \
    -PasswordFile "$STATE/vnc.passwd" -geometry 1600x1000 -depth 24 -auth "$XAUTHORITY" &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
for ((attempt=0; attempt<100; attempt++)); do
    kill -0 "$server"
    if xdpyinfo >/dev/null 2>&1; then
        break
    fi
    sleep .2
done
xdpyinfo >/dev/null
dbus-run-session -- bash -c 'ibus-daemon -drx; ibus engine libpinyin || true; exec xfce4-session' &
desktop=$!
wait -n "$server" "$desktop"
