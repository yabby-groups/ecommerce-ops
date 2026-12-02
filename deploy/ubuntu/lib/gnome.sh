#!/usr/bin/env bash

configure_gdm() {
    local choice=$1 config=/etc/gdm3/custom.conf temporary
    [[ -n $choice ]] || return 0
    [[ -f $config ]] || die 'GDM configuration unavailable'
    temporary=$(mktemp "$STATE/gdm.XXXXXX")
    python3 - "$config" "$choice" "$(id -un)" > "$temporary" <<'PY'
import re
import sys
from pathlib import Path

path, choice, operator = sys.argv[1:]
lines = Path(path).read_text().splitlines(keepends=True)
section = next((i for i, line in enumerate(lines) if line.strip() == "[daemon]"), None)
if section is None:
    lines += ["\n[daemon]\n"]
    section = len(lines) - 1
end = next((i for i in range(section + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
settings = {
    "AutomaticLoginEnable": "true" if choice == "--enable-autologin" else "false",
    "AutomaticLogin": operator,
}
remaining = [line for line in lines[section + 1:end]
             if not re.match(r"^\s*(AutomaticLoginEnable|AutomaticLogin)\s*=", line)]
lines[section + 1:end] = [f"{key}={value}\n" for key, value in settings.items()] + remaining
sys.stdout.write("".join(lines))
PY
    if ! cmp -s "$config" "$temporary"; then
        sudo install -m 0644 "$temporary" "$config.ecommerce-new"
        sudo mv -T "$config.ecommerce-new" "$config"
    fi
    rm -f "$temporary"
}

desktop_preferences() {
    local remote_choice=$1
    gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
    case "$remote_choice" in
        --remote-desktop)
            printf '%s\n' 'WAITING_FOR_HUMAN: GNOME Settings → System → Remote Desktop → Desktop Sharing.'
            printf '%s\n' 'Check network access first, then set RDP credentials in Settings. Use an approved LAN or Tailscale.'
            ;;
        --no-remote-desktop)
            if command -v grdctl >/dev/null; then grdctl rdp disable; fi ;;
    esac
}
