#!/usr/bin/env python
import sys
import os
import logging
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # Adjust path to import from parent directory
import asyncio
import socket
from aiomqtt import Client, MqttError
from datetime import datetime
import signal # For graceful shutdown
from async_proximity import proximity_sensor
from async_pimoroni import pimoroni_sensors
from async_bh1750 import bh1750_sensor
from servers import * # Importing the servers module for MQTT broker configuration

# Configure logging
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
        
    # Initialize MQTT client
    # Use an 'async with' block for automatic cleanup
    try:
        async with Client(MQTT_BROKER, MQTT_PORT, keepalive=MQTT_KEEPALIVE_INTERVAL) as client:
            logging.info(f"Connecting to MQTT broker at {MQTT_BROKER}:{MQTT_PORT} with keepalive {MQTT_KEEPALIVE_INTERVAL} seconds.")
            await asyncio.gather(
                proximity_sensor(client ,room_id, shutdown_event),  # Proximity sensor loop
                pimoroni_sensors(client, room_id, shutdown_event),  # Environment sensor loop
                bh1750_sensor(client, room_id, shutdown_event),  # BH1750 light sensor loop
                return_exceptions=True)  # Handle exceptions in tasks
        # The 'async with' block handles client.close() automatically
    except MqttError as e:
        logging.error(f"MQTT error: {e} connecting to {MQTT_BROKER}:{MQTT_PORT}")
    except Exception as e:
        logging.error(f"An unexpected error occurred: {e}") 
    finally:
        logging.info("Exiting main loop.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # This might still catch the initial Ctrl+C if it happens before the loop starts
        logging.info("\nShutdown requested (KeyboardInterrupt outside loop).")
    finally:
        logging.info("Script finished.")

