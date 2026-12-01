#!/bin/bash
set -e

if [[ ${1:-} != --service ]] && command -v systemd-escape >/dev/null; then
    unit=$(systemd-escape --template=pemesa-enviro@.service "$(id -un)")
    if systemctl is-enabled --quiet "$unit" 2>/dev/null; then
        echo "Collection is managed by $unit."
        exit 0
    fi
fi

cd -P -- "$(dirname -- "$0")"
if ! GIT_TERMINAL_PROMPT=0 timeout -k 2s 15s git pull --ff-only; then
    echo "Update unavailable; starting the installed version." >&2
fi

python=${PEMESA_PYTHON:-"$HOME/.virtualenvs/pimoroni/bin/python3"}
if [[ -z ${PEMESA_PYTHON:-} && ! -x "$python" ]]; then
    python=python3
fi

echo "Starting sensors for room_id: ${ROOM_ID:-$(hostname)}"
exec "$python" main.py
