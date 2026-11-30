#!/usr/bin/env python
import sys
import os
import asyncio
import time # Keep for initial sensor setup if needed, but use asyncio.sleep in loop
from datetime import datetime
from aiomqtt import Client, MqttError
import logging
import json
import signal
import socket

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # Adjust path to import from parent directory
from servers import * # Importing the servers module for MQTT broker configuration
from async_proximity import proximity_sensor

logging.basicConfig(
    format="%(asctime)s.%(msecs)03d %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S")

# On utilise la variable d'environnement ROOM_ID ou a défaut le nom d'hote comme localisation
room_id = os.environ.get("ROOM_ID", socket.gethostname())

# Global flag to signal shutdown
shutdown_event = asyncio.Event()

def handle_signal(sig, frame):
    """Signal handler to initiate graceful shutdown."""
    logging.info(f"\nReceived signal {sig}, initiating shutdown...")
    shutdown_event.set()
    
async def main():
    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, handle_signal)  # Handle Ctrl+C
    signal.signal(signal.SIGTERM, handle_signal) # Handle termination signals
    
    # Use an 'async with' block for automatic cleanup
    async with Client(MQTT_BROKER, MQTT_PORT, keepalive=60) as client:
        shutdown_event.clear()
        await asyncio.gather(
            #sound_sensor(client, room_id, shutdown_event),
            #light_sensor(client, room_id, shutdown_event),
            #temperature_humidity_sensor(client, room_id, shutdown_event),
            proximity_sensor(client ,room_id, shutdown_event),  # Proximity sensor loop
            return_exceptions=True)  # Handle exceptions in tasks
    # The 'async with' block handles client.close() automatically


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # This might still catch the initial Ctrl+C if it happens before the loop starts
        logging.info("\nShutdown requested (KeyboardInterrupt outside loop).")
    finally:
        logging.info("Script finished.")

