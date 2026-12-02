#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
if [[ ${1:-} == --json ]]; then
    shift
    report=$(mktemp)
    trap 'rm -f "$report"' EXIT
    exit_status=0
    bash "$DEPLOY/doctor.sh" "$@" > "$report" 2>&1 || exit_status=$?
    python3 "$DEPLOY/lib/doctor-report.py" "$report"
    exit "$exit_status"
fi
host
mode=${1:-$(deployment_mode)}
[[ $mode == desktop || $mode == server ]] || die 'Unknown deployment mode'
result=0
waiting=0
check() {
    local label=$1
    shift
    if "$@" >/dev/null 2>&1; then
        printf 'PASS %s\n' "$label"
    else
        printf 'FAIL %s\n' "$label"
        result=2
    fi
}
printf 'PASS Ubuntu 26.04 LTS amd64, ordinary operator UID %s\n' "$(id -u)"
printf 'PASS diagnostic mode=%s configured=%s detected=%s\n' "$mode" "$(deployment_mode)" "$(detect_mode)"
if [[ $mode == desktop ]]; then
    if graphical_session; then
        printf 'PASS active local %s graphical session\n' "$SESSION_TYPE"
        printf 'PASS desktop environment hint=%s\n' "$(printf '%s' "${XDG_CURRENT_DESKTOP:-unknown}" | tr -cd 'A-Za-z0-9_.:-')"
        check 'DISPLAY / WAYLAND_DISPLAY / XDG_RUNTIME_DIR match the active session' desktop_environment
        check 'D-Bus session responds' timeout 5 dbus-send --session --print-reply \
            --dest=org.freedesktop.DBus / org.freedesktop.DBus.ListNames
        check 'graphical session unlocked' test "$(loginctl show-session "$SESSION_ID" -p LockedHint --value)" = no
    else
        waiting=1
        printf 'WAITING_FOR_DESKTOP no active local graphical session\n'
        result=2
    fi
    if (( waiting )); then
        printf 'WAITING_FOR_DESKTOP Chrome, scheduler and backup timer start on desktop login\n'
    else
        check 'desktop Chrome service' systemctl --user is-active --quiet "$(desktop_unit browser).service"
    check 'desktop scheduler service' systemctl --user is-active --quiet "$(desktop_unit scheduler).service"
    check 'desktop backup timer' systemctl --user is-active --quiet "$(desktop_unit backup).timer"
    fi
    if command -v grdctl >/dev/null; then
        check 'GNOME Remote Desktop status query available' timeout 5 grdctl status
        remote_status=$(LC_ALL=C timeout 5 grdctl status 2>/dev/null || true)
        if [[ $remote_status == *'Status: enabled'* ]]; then
            printf 'PASS GNOME Remote Desktop user RDP enabled; UNKNOWN same-session sharing and network restrictions\n'
        else
            printf 'UNKNOWN GNOME user RDP sharing inactive or unavailable\n'
        fi
    else
        printf 'UNKNOWN remote desktop capability; GNOME grdctl unavailable\n'
    fi
    if [[ -f $STATE/autostart && -f $(cat "$STATE/autostart") ]]; then
        printf 'PASS project XDG login autostart entry exists; UNKNOWN actual login recovery\n'
    else
        printf 'FAIL automatic launch at login; manual start available\n'
    fi
    if graphical_session; then
        socket="/run/user/$(id -u)/bus"
        if keyring=$(timeout 5 busctl --address="unix:path=$socket" get-property \
            org.freedesktop.secrets /org/freedesktop/secrets/collection/login \
            org.freedesktop.Secret.Collection Locked 2>/dev/null); then
            case "$keyring" in
                'b false') printf 'PASS login keyring reports unlocked\n' ;;
                'b true') printf 'WAITING_FOR_HUMAN unlock the GNOME login keyring\n' ;;
            esac
        else
            printf 'UNKNOWN GNOME login keyring lock status\n'
        fi
    else
        printf 'UNKNOWN GNOME login keyring until desktop login\n'
    fi
    if command -v gsettings >/dev/null && desktop_environment; then
        for setting in 'org.gnome.desktop.session idle-delay' 'org.gnome.desktop.screensaver lock-enabled' \
            'org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type' \
            'org.gnome.settings-daemon.plugins.power sleep-inactive-ac-timeout' \
            'org.gnome.settings-daemon.plugins.power sleep-inactive-battery-type' \
            'org.gnome.settings-daemon.plugins.power sleep-inactive-battery-timeout'; do
            read -r schema key <<< "$setting"
            if value=$(gsettings get "$schema" "$key" 2>/dev/null) && [[ $value =~ ^[a-zA-Z0-9_\ \'-]+$ ]]; then
                printf 'PASS read %s %s\n' "$key" "$value"
            else
                printf 'UNKNOWN %s\n' "$key"
            fi
        done
    else
        printf 'UNKNOWN desktop power and screen lock policy from this session\n'
    fi
    lid=$(systemd-analyze cat-config systemd/logind.conf 2>/dev/null |
        awk -F= '/^HandleLidSwitch(-[A-Za-z]+)?=/{print $1"="$2; found=1} END{if(!found)print "distribution default"}' |
        tr -cd 'A-Za-z0-9_= \n-')
    printf 'UNKNOWN actual lid, suspend and display-off behavior (logind configuration: %s)\n' "$lid"
else
    owned_units
    for unit in ecommerce-desktop.service ecommerce-browser.service ecommerce-scheduler.service ecommerce-backup.timer; do
        check "$unit" systemctl is-active --quiet "$unit"
    done
    listeners=$(ss -H -ltn 'sport = :5919' | awk '{print $4}')
    if [[ -n $listeners ]] && ! printf '%s\n' "$listeners" | grep -qEv '^(127\.0\.0\.1|\[::1\]):5919$'; then
        printf 'PASS VNC loopback\n'
    else
        printf 'FAIL VNC listener missing or outside loopback\n'
        result=2
    fi
    check 'persistent desktop enabled at system boot' systemctl is-enabled --quiet ecommerce-desktop.service
fi

if [[ -x $PY ]]; then
    if chrome=$("$PY" -c 'from ecommerce_ops import browser; print(browser.chrome_path())' 2>/dev/null); then
        printf 'PASS Chrome executable %s\n' "${chrome/#$ROOT/<project>}"
    else
        printf 'FAIL compatible Chrome executable\n'
        result=2
    fi
    if (( ! waiting )); then
        check 'owned Chrome process, project Profile and loopback DevTools port' \
        "$PY" -c 'from ecommerce_ops import browser; browser.endpoint()'
    check 'official MCP list_pages against owned Chrome (requires an idle MCP session)' timeout 25 "$PY" -m scripts.smoke --probe
    fi
    if status=$(runtime diagnostic 2>/dev/null); then
        printf 'PASS project task and handoff state %s\n' "$status"
    else
        printf 'FAIL read project tasks and handoff state\n'
        result=2
    fi
    check 'project runtime paths and MCP configuration' "$PY" -m ecommerce_ops.host check-isolation
else
    printf 'FAIL project Python and runtime\n'
    result=2
fi
if version=$(timeout 15 bash "$DEPLOY/agent.sh" --version 2>/dev/null) && [[ $version =~ ^codex-cli\ [0-9a-zA-Z.-]+$ ]]; then
    printf 'PASS %s\n' "$version"
else
    printf 'FAIL project Codex version\n'
    result=2
fi
if timeout 15 bash "$DEPLOY/agent.sh" login status >/dev/null 2>&1; then
    printf 'PASS project Codex authentication\n'
else
    printf 'WAITING_FOR_HUMAN project Codex authentication\n'
fi
printf 'PASS memory and disk observations %s\n' "$(free -m | awk '/^Mem:/ {printf "available_ram_mb=%s ", $7}'; df -Pm "$ROOT" | awk 'NR==2 {printf "available_disk_mb=%s", $4}')"
check 'project skills present' test -f "$ROOT/.agents/skills/system-init/SKILL.md"
check 'runtime directory owner' test -O "$ROOT/.runtime"
if [[ -f /run/reboot-required ]]; then
    printf 'WARN system packages request a reboot\n'
fi
printf 'UNKNOWN actual Codex MCP use, manual and remote handoff, logout and reboot until observed\n'
exit "$result"
