#!/bin/bash
set -eu

if (( EUID == 0 )); then
    echo "Run this installer as the station user, without sudo." >&2
    exit 1
fi

station=$(cd -- "$(dirname -- "$0")" && pwd -P)
unit=$(systemd-escape --template=pemesa-enviro@.service "$(id -un)")
install_dir="$HOME/.local/share/pemesa-enviro"

mkdir -p "$install_dir"
ln -sfnT "$station" "$install_dir/station"
sudo install -m 0644 "$station/pemesa-enviro@.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable "$unit"
echo "$unit enabled. Collection will start at the next boot."
