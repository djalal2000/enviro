#!/usr/bin/env python
import sys
import os
import logging
import asyncio
import socket
from aiomqtt import Client, MqttError
from datetime import datetime
import signal # For graceful shutdown

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # Adjust path to import from parent directory
from async_proximity import proximity_sensor
from async_enviroplus import enviro_sensors
from servers import * # Importing the servers module for MQTT broker configuration
from display import display_message, close_display  # Importing the display function

BLUE = (0, 0, 255)
RED = (255, 0, 0)
GREEN = (0, 128, 0)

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
    display_message("Stopping...", color=BLUE)  # Display shutdown message
    shutdown_event.set()

async def main():
    display_message("Starting...", color=BLUE)  # Display startup message

    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, handle_signal)  # Handle Ctrl+C
    signal.signal(signal.SIGTERM, handle_signal) # Handle termination signals
    
            
    # Initialize MQTT client
    # Use an 'async with' block for automatic cleanup
    try:
        async with Client(MQTT_BROKER, MQTT_PORT, keepalive=MQTT_KEEPALIVE_INTERVAL) as client:
            logging.info(f"Connecting to MQTT broker at {MQTT_BROKER}:{MQTT_PORT} with keepalive {MQTT_KEEPALIVE_INTERVAL} seconds.")
            display_message("Running", color=GREEN)  # Display startup message
            await asyncio.gather(
                proximity_sensor(client ,room_id, shutdown_event),  # Proximity sensor loop
                enviro_sensors(client, room_id, shutdown_event),  # Enviro sensors loop
                return_exceptions=True)  # Handle exceptions in tasks
        # The 'async with' block handles client.close() automatically
    except MqttError as e:
        display_message("MQTT Error", color=RED)  # Display error message
        logging.error(f"MQTT error: {e} connecting to {MQTT_BROKER}:{MQTT_PORT}")
    except Exception as e:
        display_message("Unexpected Error", color=RED)
        logging.error(f"An unexpected error occurred: {e}") 
    finally:
        logging.info("Exiting main loop.")

if __name__ == "__main__":
    logging.info("""main.py - Print readings from the enviro & beacons sensor.
        Press Ctrl+C to exit!
        """)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # This might still catch the initial Ctrl+C if it happens before the loop starts
        logging.info("KeyboardInterrupt caught, shutting down gracefully...")
    finally:
        close_display()
        logging.info("Script finished.")

