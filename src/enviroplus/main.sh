#!/bin/bash
# Give Wi-Fi time to reconnect after boot.
sleep 5

cd "$(dirname "$0")"

echo "Current directory: $(pwd)"

echo "Pulling current version"
git pull

source ~/.virtualenvs/pimoroni/bin/activate
echo starting sensors for room_id: ${ROOM_ID:-$(hostname)}
python3 main.py
