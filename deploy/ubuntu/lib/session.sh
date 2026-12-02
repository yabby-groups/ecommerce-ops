#!/usr/bin/env bash

graphical_session() {
    local session owner kind seat remote active
    session=$(loginctl show-seat seat0 -p ActiveSession --value 2>/dev/null) || return 1
    [[ -n $session ]] || return 1
    owner=$(loginctl show-session "$session" -p User --value) || return 1
    kind=$(loginctl show-session "$session" -p Type --value) || return 1
    seat=$(loginctl show-session "$session" -p Seat --value) || return 1
    remote=$(loginctl show-session "$session" -p Remote --value) || return 1
    active=$(loginctl show-session "$session" -p Active --value) || return 1
    [[ $owner == "$(id -u)" && $seat == seat0 && $remote == no && $active == yes ]] || return 1
    [[ $kind == wayland || $kind == x11 ]] || return 1
    SESSION_ID=$session
    SESSION_TYPE=$kind
}

desktop_environment() {
    graphical_session || return 1
    # Launch from the actual desktop. SSH must not supply an X-forwarding display.
    [[ ${XDG_SESSION_ID:-} == "$SESSION_ID" || ( -z ${XDG_SESSION_ID:-} && -z ${SSH_CONNECTION:-} ) ]] || return 1
    [[ ${XDG_RUNTIME_DIR:-} == "/run/user/$(id -u)" && -O $XDG_RUNTIME_DIR && -S $XDG_RUNTIME_DIR/bus ]] || return 1
    [[ ${DBUS_SESSION_BUS_ADDRESS:-} == "unix:path=$XDG_RUNTIME_DIR/bus" ]] || return 1
    case "$SESSION_TYPE" in
        wayland)
            [[ ${WAYLAND_DISPLAY:-} =~ ^wayland-[0-9]+$ && -S $XDG_RUNTIME_DIR/$WAYLAND_DISPLAY ]] || return 1 ;;
        x11)
            [[ ${DISPLAY:-} =~ ^:([0-9]+)(\.[0-9]+)?$ && -S /tmp/.X11-unix/X${BASH_REMATCH[1]} ]] || return 1 ;;
    esac
}

detect_mode() {
    local kind
    kind=$(loginctl show-session "$(loginctl show-seat seat0 -p ActiveSession --value 2>/dev/null)" -p Type --value 2>/dev/null || true)
    if [[ $kind == wayland || $kind == x11 ]] ||
        systemctl is-active --quiet display-manager.service ||
        dpkg-query -W -f='${Status}\n' ubuntu-desktop ubuntu-desktop-minimal gnome-shell plasma-workspace xfce4-session lxde-session cinnamon mate-session-manager 2>/dev/null |
            grep -F 'install ok installed' >/dev/null; then
        printf 'desktop\n'
    else
        printf 'server\n'
    fi
}
