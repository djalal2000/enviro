#!/bin/bash
#  démarre le scan des capteurs grovepi
# 

echo "Waiting for the network to come up"
sleep 10
# Get the directory of this script and change to it
cd "$(dirname "$0")"


# Confirm the directory change (for debugging)
echo "Current directory: $(pwd)"

# Pull current version
echo "Pulling current version"
git pull

echo starting sensors for room_id: ${ROOM_ID:-$(hostname)}

# Scan des capteurs et envoi sur MQTT
.venv/bin/python3 main.py
