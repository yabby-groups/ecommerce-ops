#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
action=interactive
requested=
system_chrome=0
operations_units=0
workstation=
gnome=0
remote_choice=
login_choice=
source "$DEPLOY/lib/gnome.sh"
migration_source=
migration_mode=
usage='Usage: setup.sh [--mode desktop|server] [--plan|--apply|--resume|--check] [--allow-system-chrome] [--install-operations] [--migration-plan SOURCE MODE]'
while (( $# )); do
    case "$1" in
        --mode)
            [[ -z $requested && ${2:-} =~ ^(desktop|server)$ ]] || die "$usage"
            requested=$2
            shift ;;
        --plan|--apply|--resume|--check)
            [[ $action == interactive ]] || die "$usage"
            action=$1 ;;
        --migration-plan)
            [[ -z $migration_source && ${2:-} =~ ^(macos|windows|ubuntu-desktop|ubuntu-server)$ &&
                ${3:-} =~ ^(attach|sync|import)$ ]] || die "$usage"
            migration_source=$2
            migration_mode=$3
            shift 2 ;;
        --install-operations) operations_units=1 ;;
        --allow-system-chrome) system_chrome=1 ;;
        --install-gnome) workstation=1; gnome=1 ;;
        --existing-desktop) workstation=1 ;;
        --remote-desktop|--no-remote-desktop) remote_choice=$1 ;;
        --enable-autologin|--disable-autologin) login_choice=$1 ;;
        *) die "$usage" ;;
    esac
    shift
done
host
previous=$(deployment_mode)
mode=${requested:-$previous}
if [[ $action == --check ]]; then
    exec bash "$DEPLOY/doctor.sh" "$mode"
fi
if [[ $mode == server || $previous == server ]]; then
    owned_units
fi
source "$DEPLOY/profiles/$mode.conf"
if [[ -n $workstation ]]; then
    packages+=(wget fonts-noto-cjk)
    if (( gnome )) && [[ $(detect_mode) != desktop ]]; then
        packages+=(ubuntu-desktop-minimal gnome-keyring libpam-gnome-keyring)
    fi
    if [[ $remote_choice == --remote-desktop ]]; then
        packages+=(gnome-remote-desktop)
    fi
    printf 'Workstation desktop installation=%s remote sharing=%s automatic login=%s\n' \
        "$gnome" "${remote_choice:-unchanged}" "${login_choice:-unchanged}"
    printf 'sudo: %s. Reboot required: %s\n' \
        "$(sudo -n true 2>/dev/null && printf available || printf interactive-or-unavailable)" \
        "$(test -f /run/reboot-required && printf yes || printf no)"
    df -Pk "$ROOT" /
    ss -H -ltn 'sport = :3389'
fi
missing=()
for package in "${packages[@]}"; do
    [[ $(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true) == 'install ok installed' ]] || missing+=("$package")
done
chrome=0
command -v google-chrome-stable >/dev/null || command -v google-chrome >/dev/null ||
    [[ -x $ROOT/.runtime/tools/google-chrome/opt/google/chrome/google-chrome ]] || chrome=1
printf '%s\n' "$PRETTY_NAME $(dpkg --print-architecture), user $(id -un), $(nproc) CPU, $ROOT"
df -h "$ROOT"
free -h
printf 'Current desktop: %s\n' "${XDG_SESSION_TYPE:-none}"
for binary in git sudo python3 node uv codex google-chrome-stable Xtigervnc; do
    printf '%s %s\n' "$binary" "$(command -v "$binary" || true)"
done
apt-cache policy
printf 'APT packages to install: %s\n' "${missing[*]:-none}"
printf 'Deployment mode: %s\n' "$mode"
if [[ -n $migration_source ]]; then
    [[ $migration_mode != attach || $migration_source == "ubuntu-$mode" ]] ||
        die 'Attach only supports an existing Chrome on this host'
    printf 'Optional browser migration plan: %s to Ubuntu %s via %s\n' "$migration_source" "$mode" "$migration_mode"
fi
migration_plan() {
    if [[ -n $migration_source ]]; then
        bash scripts/browser-migration/prepare.sh "$migration_source" "$migration_mode"
    fi
    printf 'Optional browser data migration: docs/browser-migration.md\n'
}
if [[ $mode == server ]]; then
    printf 'Install official system Chrome if needed: %s\n' "$chrome"
    printf 'Prepare locked project runtime, persistent X11 on :19 (VNC loopback 5919), and system services\n'
else
    printf 'Prepare locked project runtime, current desktop session and project shortcuts\n'
    printf 'Project-local Chrome needed: %s. System fallback authorized: %s\n' "$chrome" "$system_chrome"
    if graphical_session; then
        printf 'PASS active %s desktop for current operator\n' "$SESSION_TYPE"
    else
        printf 'WAITING_FOR_DESKTOP\n'
    fi
fi
for domain in github.com nodejs.org dl.google.com registry.npmjs.org; do
    getent ahosts "$domain" >/dev/null && printf 'DNS PASS %s\n' "$domain" || printf 'DNS BLOCKED %s\n' "$domain"
done
if [[ $mode == server ]] && ! systemctl is-active --quiet ecommerce-desktop.service; then
    [[ ! -e /tmp/.X19-lock && ! -S /tmp/.X11-unix/X19 ]] || die 'X11 display :19 already in use'
    [[ -z $(ss -H -ltn 'sport = :5919') ]] || die 'TCP 5919 already in use'
fi
[[ $action != --plan ]] || exit 0
if [[ $action == interactive ]]; then
    read -r -p 'Apply these host changes? [y/N] ' answer
    [[ $answer == y || $answer == Y ]] || exit 0
fi
mkdir -p "$STATE" "$ROOT/.runtime/"{logs,tools,bin,temp,locks}
exec 9>"$ROOT/.runtime/locks/host-setup"
flock -n 9 || die 'Another deployment is running'
exec > >(tee -a "$ROOT/.runtime/logs/host-setup.log") 2>&1
stage=preflight
trap 'printf "BLOCKED stage=%s line=%s. Run setup.sh --resume after correcting the error.\n" "$stage" "$LINENO" >&2' ERR
step() { stage=$1; printf '%s %s\n' "$(date -Is)" "$stage"; printf '%s\n' "$stage" > "$STATE/stage"; }
exec 8>"$ROOT/.runtime/locks/desktop-lifecycle"
flock -n 8 || die 'Desktop lifecycle operation in progress'
if [[ $(deployment_mode) != "$mode" ]]; then
    [[ ! -e /etc/systemd/system/ecommerce-desktop.service ]] ||
        die 'Stop and uninstall the Server services before switching modes'
    if systemctl --user is-active --quiet "$(desktop_unit browser).service" ||
        systemctl --user is-active --quiet "$(desktop_unit scheduler).service"; then
        die 'Stop the Desktop services before switching modes'
    fi
    [[ ! -e $STATE/autostart ]] || die 'Uninstall the Desktop autostart before switching modes'
    if [[ -x $PY ]]; then
        "$PY" -m ecommerce_ops.host check-profile-idle
    fi
fi
printf '%s\n' "$mode" > "$STATE/mode.tmp"
mv -f "$STATE/mode.tmp" "$STATE/mode"
exec 8>&-
step packages
if [[ -n $workstation ]]; then
    if ! sudo -n true 2>/dev/null; then
        [[ -t 0 ]] && sudo -v || die 'sudo authorization required'
    fi
    available_mb=$(awk '/MemAvailable:/ {print int($2 / 1024)}' /proc/meminfo)
    disk_mb=$(df -Pm / "$ROOT" | awk 'NR > 1 && (min == "" || $4 < min) {min=$4} END {print min}')
    (( available_mb >= 768 && disk_mb >= 4096 )) || die 'Need at least 768 MiB available RAM and 4 GiB free disk'
    if [[ -n $(dpkg --audit) ]]; then
        sudo dpkg --configure -a
    fi
fi
if (( ${#missing[@]} )) || { [[ $mode == server ]] && (( chrome )); }; then
    sudo apt-get update -o APT::Update::Error-Mode=any
fi
if (( ${#missing[@]} )); then
    for package in "${missing[@]}"; do
        apt-cache show "$package" >/dev/null || die "APT package unavailable: $package"
    done
    sudo apt-get install -y --no-install-recommends "${missing[@]}"
    if [[ " ${missing[*]} " == *' ubuntu-desktop-minimal '* ]]; then
        sudo systemctl set-default graphical.target
    fi
fi
if (( chrome )); then
    deb="$ROOT/.runtime/temp/google-chrome.deb"
    curl -fLSs --retry 2 --max-time 300 https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -o "$deb"
    if [[ $mode == desktop && -z $workstation ]]; then
        chrome_dir=$(mktemp -d "$ROOT/.runtime/tools/google-chrome.XXXXXX")
        dpkg-deb -x "$deb" "$chrome_dir"
        if "$chrome_dir/opt/google/chrome/google-chrome" --version; then
            mv "$chrome_dir" "$ROOT/.runtime/tools/google-chrome"
        else
            rm -rf -- "$chrome_dir"
            (( system_chrome )) || die 'Local Chrome failed its loader check. Review Chrome dependencies or use --allow-system-chrome.'
            sudo apt-get update
            sudo apt-get install -y "$deb"
        fi
    else
        sudo apt-get install -y "$deb"
    fi
    rm -f "$deb"
fi
step runtime
if [[ -n $workstation ]]; then
    python3 scripts/bootstrap.py --install-only --system-python
else
    python3 scripts/bootstrap.py --install-only
fi
bash "$DEPLOY/install-agent-browser.sh"
python3 "$DEPLOY/lib/install-codex.py"
# Generate config and migrate directly. Browser and Codex auth are verified separately.
"$PY" - <<'PYTHON'
from datetime import datetime, timezone
from ecommerce_ops import configuration, db, local

local.setup()
if db.DATABASE.is_file():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    db.transfer(f"pre-setup-{stamp}.sqlite3")
db.migrate()
configuration.configure()
PYTHON
if (( operations_units )); then
    bash "$DEPLOY/install-operations.sh" --apply
fi

if [[ $mode == desktop ]]; then
    step shortcuts
    bash "$DEPLOY/desktop/integrate.sh" render
    if [[ -n $workstation ]]; then
        step session-configuration
        configure_gdm "$login_choice"
        if [[ -n $remote_choice ]]; then
            printf '%s\n' "$remote_choice" > "$STATE/desktop-sharing"
        elif [[ ! -e $STATE/desktop-sharing ]]; then
            touch "$STATE/desktop-sharing"
        fi
        step waiting-for-desktop
        bash "$DEPLOY/desktop/integrate.sh" --install-autostart
        bash "$DEPLOY/desktop/integrate.sh" --install-menu
        if (( gnome )) && [[ $(systemctl show display-manager.service -p Id --value) == gdm.service ]] &&
            ! systemctl is-active --quiet display-manager.service; then
            sudo systemctl start --no-block display-manager.service
        fi
        if [[ -e /run/reboot-required ]]; then
            printf 'WARN reboot requested by system packages. Resume with bash deploy/ubuntu/bootstrap.sh --resume.\n'
        fi
    fi
    if ! desktop_environment; then
        step waiting-for-desktop
        migration_plan
        printf 'WAITING_FOR_DESKTOP: sign into the local GNOME session and run deploy/ubuntu/start.sh.\n'
        exit 0
    fi
    step desktop-ready
    if ! bash "$DEPLOY/start.sh"; then
        desktop_environment || die 'WAITING_FOR_DESKTOP'
        if command -v google-chrome-stable >/dev/null || command -v google-chrome >/dev/null; then
            die 'System Chrome or desktop services failed readiness'
        fi
        (( system_chrome )) || die 'Inspect the local Chrome failure before authorizing --allow-system-chrome'
        bash "$DEPLOY/stop.sh" --all
        curl -fLSs --retry 2 --max-time 300 https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -o "$ROOT/.runtime/temp/google-chrome.deb"
        sudo apt-get update
        sudo apt-get install -y "$ROOT/.runtime/temp/google-chrome.deb"
        rm -f "$ROOT/.runtime/temp/google-chrome.deb"
        bash "$DEPLOY/start.sh"
    fi
    migration_plan
    step complete
    printf 'Codex authentication: bash deploy/ubuntu/agent.sh login\n'
    exit 0
fi

step desktop-credential
if [[ ! -s $STATE/vnc.passwd ]]; then
    [[ -t 0 ]] || die 'Run tigervncpasswd .runtime/host/vnc.passwd interactively, then setup.sh --resume'
    tigervncpasswd "$STATE/vnc.passwd"
fi
[[ -f $STATE/vnc.passwd && ! -L $STATE/vnc.passwd ]] || die 'Invalid VNC credential file'
chmod 600 "$STATE/vnc.passwd"
step services
owned_units
for unit in "${UNITS[@]}"; do
    target="$STATE/$unit"
    { printf '# ecommerce-ops %s\n' "$ROOT"; sed -e "s|@ROOT@|$ROOT|g" -e "s|@USER@|$(id -un)|g" "$DEPLOY/services/$unit"; } > "$target"
done
systemd-analyze verify "${UNITS[@]/#/$STATE/}"
for unit in "${UNITS[@]}"; do
    sudo install -o root -g root -m 0644 "$STATE/$unit" "/etc/systemd/system/$unit"
done
sudo systemctl daemon-reload
sudo systemctl enable --now ecommerce-desktop.service ecommerce-browser.service ecommerce-broker.service ecommerce-scheduler.service ecommerce-backup.timer
step readiness
timeout 60 bash -c '
    until "$1" -c "from ecommerce_ops import browser; browser.endpoint()" >/dev/null 2>&1; do
        sleep 1
    done
' _ "$PY"
for unit in ecommerce-desktop.service ecommerce-browser.service ecommerce-broker.service ecommerce-scheduler.service ecommerce-backup.timer; do
    systemctl is-active --quiet "$unit"
done
migration_plan
step complete
printf 'SSH tunnel on macOS, Windows or Ubuntu: ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5919:127.0.0.1:5919 %s@SERVER\n' "$(id -un)"
printf 'TigerVNC Viewer: 127.0.0.1::5919\n'
printf 'Codex authentication: bash deploy/ubuntu/agent.sh login\n'
