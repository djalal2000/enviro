#!/bin/bash
#  démarre le scan des capteurs grovepi
# 
# Usage: ROOM_ID="ID de la pièce" ~/pemeseEHPAD/src/grovepi/main.sh
# Get the directory of this script and change to it
cd "$(dirname "$0")"


# Confirm the directory change (for debugging)
echo "Current directory: $(pwd)"

# Pull current version
echo "Pulling current version"
git pull

# Scan des capteurs et envoi sur MQTT
echo starting sensors for room_id: ${ROOM_ID:-$(hostname)}
python3 main.py
