#!/bin/bash
# Wait for the network to come uo
sleep 5
#  démarre le scan des capteurs grovepi
# 

# Get the directory of this script and change to it
cd "$(dirname "$0")"


# Confirm the directory change (for debugging)
echo "Current directory: $(pwd)"

# Pull current version
echo "Pulling current version"
git pull

source ~/.virtualenvs/pimoroni/bin/activate
# Scan des capteurs / proximité et envoi sur MQTT
echo starting sensors for room_id: ${ROOM_ID:-$(hostname)}
python3 main.py
