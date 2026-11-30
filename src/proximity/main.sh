#!/bin/bash
#  démarre le scan des  beacons BLE
# 

# Get the directory of this script and change to it
cd "$(dirname "$0")"


# Confirm the directory change (for debugging)
echo "Current directory: $(pwd)"

# Pull current version
echo "Pulling current version"
git pull

source .venv/bin/activate
# Scan des beacons et envoi sur MQTT
echo starting sensors for room_id: ${ROOM_ID:-$(hostname)}
python3 main.py
