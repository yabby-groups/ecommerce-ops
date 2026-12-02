#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/../lib/common.sh"
host
[[ $(deployment_mode) == desktop ]] || die 'Desktop deployment is required'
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
        config="$HOME/.codex/config.toml"
        if [[ ! -f $config ]]; then
            printf 'Create %s with your Codex API provider and model settings.\n' "$config"
            read -r -p 'Press Enter to close.'
            exit 2
        fi
        key_name=$("$PY" -c '
import sys
import tomllib

with open(sys.argv[1], "rb") as file:
    config = tomllib.load(file)
provider = config.get("model_provider")
print(config.get("model_providers", {}).get(provider, {}).get("env_key", ""))
' "$config")
        if [[ $key_name =~ ^[a-zA-Z_][a-zA-Z0-9_]*$ && -z ${!key_name:-} ]]; then
            IFS= read -rs -p "API key ($key_name): " provider_key
            printf '\n'
            [[ -n $provider_key ]] || exit 2
            export "$key_name=$provider_key"
            unset provider_key
        fi
        exec env -u CODEX_HOME "$ROOT/.runtime/bin/codex" ;;
    browser) bash "$DEPLOY/lib/native.sh" activate ;;
    status)
        bash "$DEPLOY/doctor.sh" || true
        if [[ -t 0 ]]; then read -r -p 'Press Enter to close.'; fi ;;
    pause) runtime queue handoff ;;
    resume)
        desktop_environment || die 'WAITING_FOR_DESKTOP'
        runtime queue release
        runtime queue continue ;;
    *) die 'Invalid shortcut action' ;;
esac
