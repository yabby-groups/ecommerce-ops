#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/../lib/common.sh"
host
[[ $(deployment_mode) == desktop ]] || die 'Desktop deployment is required'
shortcuts="$STATE/shortcuts"
applications="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
autostart="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
prefix=$(desktop_unit desktop)
entries=(ecommerce-ops browser status pause resume codex results)

install_entry() {
    local entry=$1 destination=$2
    [[ ! -e $destination ]] || grep -Fxq "X-Ecommerce-Checkout=$ROOT" "$destination" ||
        die 'Shortcut belongs to another installation'
    mkdir -p "$(dirname -- "$destination")"
    install -m 0644 "$shortcuts/$entry.desktop" "$destination"
}
remove_entry() {
    local destination=$1
    if [[ -f $destination ]] && grep -Fxq "X-Ecommerce-Checkout=$ROOT" "$destination"; then
        rm -- "$destination"
    fi
}
case "${1:-}" in
    render)
        mkdir -p "$shortcuts"
        for entry in "${entries[@]}"; do
            sed "s|@ROOT@|$ROOT|g" "$DEPLOY/desktop/$entry.desktop.in" > "$shortcuts/$entry.desktop"
        done ;;
    --install-codex)
        install_entry codex "$applications/$prefix-codex.desktop" ;;
    --install-menu)
        for entry in "${entries[@]}"; do
            install_entry "$entry" "$applications/$prefix-$entry.desktop"
        done ;;
    --install-autostart)
        install_entry ecommerce-ops "$autostart/$prefix.desktop"
        sed -i 's/^Terminal=true$/Terminal=false/' "$autostart/$prefix.desktop"
        printf '%s\n' "$autostart/$prefix.desktop" > "$STATE/autostart" ;;
    remove)
        for entry in "${entries[@]}"; do
            remove_entry "$applications/$prefix-$entry.desktop"
        done
        if [[ -f $STATE/autostart ]]; then
            remove_entry "$(cat "$STATE/autostart")"
            rm -f "$STATE/autostart"
        fi ;;
    *) die 'Usage: integrate.sh render|--install-codex|--install-menu|--install-autostart|remove' ;;
esac
