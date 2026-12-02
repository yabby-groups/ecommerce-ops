#!/usr/bin/env bash
set -eu
for ((attempt=0; attempt<100; attempt++)); do
    if xdpyinfo >/dev/null 2>&1; then
        exit 0
    fi
    sleep .2
done
exit 2
