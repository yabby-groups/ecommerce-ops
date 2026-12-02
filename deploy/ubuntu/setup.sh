#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh"
mode=${1:-interactive}
[[ $# -le 1 ]] || die 'Usage: setup.sh [--plan|--apply|--resume|--check]'
case "$mode" in
    --check) exec bash "$DEPLOY/doctor.sh" ;;
    interactive|--plan|--apply|--resume) ;;
    *) die 'Usage: setup.sh [--plan|--apply|--resume|--check]' ;;
esac
host
owned_units

packages=(git ca-certificates curl xz-utils unzip python3 dbus-x11 xfce4-session xfwm4 xfce4-panel xfdesktop4 xfce4-settings xauth x11-utils tigervnc-standalone-server tigervnc-tools fonts-noto-cjk ibus ibus-libpinyin)
if ! systemctl is-active --quiet ssh.service && ! systemctl is-active --quiet ssh.socket; then
    packages+=(openssh-server)
fi
missing=()
for package in "${packages[@]}"; do
    [[ $(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true) == 'install ok installed' ]] || missing+=("$package")
done
chrome=0
command -v google-chrome-stable >/dev/null || command -v google-chrome >/dev/null || chrome=1
printf '%s\n' "$PRETTY_NAME $(dpkg --print-architecture), user $(id -un), $(nproc) CPU, $ROOT"
df -h "$ROOT"
free -h
printf 'Current desktop: %s\n' "${XDG_SESSION_TYPE:-none}"
for binary in git sudo python3 node uv codex google-chrome-stable Xtigervnc; do
    printf '%s %s\n' "$binary" "$(command -v "$binary" || true)"
done
apt-cache policy
printf 'APT packages to install: %s\n' "${missing[*]:-none}"
printf 'Install official system Chrome: %s\n' "$chrome"
printf 'Prepare locked project runtime, configure persistent X11 on :19 (VNC loopback 5919), and register %s\n' "${UNITS[*]}"
for domain in github.com nodejs.org dl.google.com registry.npmjs.org; do
    getent ahosts "$domain" >/dev/null && printf 'DNS PASS %s\n' "$domain" || printf 'DNS BLOCKED %s\n' "$domain"
done
if ! systemctl is-active --quiet ecommerce-desktop.service; then
    [[ ! -e /tmp/.X19-lock && ! -S /tmp/.X11-unix/X19 ]] || die 'X11 display :19 already in use'
    [[ -z $(ss -H -ltn 'sport = :5919') ]] || die 'TCP 5919 already in use'
fi
[[ $mode != --plan ]] || exit 0
if [[ $mode == interactive ]]; then
    read -r -p 'Apply these host changes? [y/N] ' answer
    [[ $answer == y || $answer == Y ]] || exit 0
fi
command -v sudo >/dev/null || die 'sudo is required'
sudo -v
mkdir -p "$STATE" "$ROOT/.runtime/"{logs,tools,bin,temp,locks}
exec 9>"$ROOT/.runtime/locks/host-setup"
flock -n 9 || die 'Another deployment is running'
exec > >(tee -a "$ROOT/.runtime/logs/host-setup.log") 2>&1
stage=preflight
trap 'printf "BLOCKED stage=%s line=%s. Run setup.sh --resume after correcting the error.\n" "$stage" "$LINENO" >&2' ERR
step() { stage=$1; printf '%s %s\n' "$(date -Is)" "$stage"; printf '%s\n' "$stage" > "$STATE/stage"; }
step packages
if (( ${#missing[@]} || chrome )); then
    sudo apt-get update
fi
if (( ${#missing[@]} )); then
    sudo apt-get install -y --no-install-recommends "${missing[@]}"
fi
if (( chrome )); then
    curl -fLSs --retry 2 --max-time 300 https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -o "$ROOT/.runtime/temp/google-chrome.deb"
    sudo apt-get install -y "$ROOT/.runtime/temp/google-chrome.deb"
    rm -f "$ROOT/.runtime/temp/google-chrome.deb"
fi
step runtime
python3 scripts/bootstrap.py --install-only
python3 "$DEPLOY/lib/install-codex.py"
# Generate config and migrate directly. Browser and Codex auth are verified separately.
"$PY" -c 'from ecommerce_ops import configuration, db, local; local.setup(); db.migrate(); configuration.configure()'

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
sudo systemctl enable --now ecommerce-desktop.service ecommerce-browser.service ecommerce-scheduler.service ecommerce-backup.timer
step readiness
timeout 60 bash -c '
    until "$1" -c "from ecommerce_ops import browser; browser.endpoint()" >/dev/null 2>&1; do
        sleep 1
    done
' _ "$PY"
for unit in ecommerce-desktop.service ecommerce-browser.service ecommerce-scheduler.service ecommerce-backup.timer; do
    systemctl is-active --quiet "$unit"
done
step complete
printf 'SSH tunnel on macOS, Windows or Ubuntu: ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5919:127.0.0.1:5919 %s@SERVER\n' "$(id -un)"
printf 'TigerVNC Viewer: 127.0.0.1::5919\n'
printf 'Codex authentication: bash deploy/ubuntu/agent.sh login\n'
