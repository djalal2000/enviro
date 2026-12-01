#!/usr/bin/env python
import asyncio
import logging
import os
import signal
import socket
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from async_proximity import proximity_sensor
from async_enviroplus import enviro_sensors
from delivery import StationDelivery
from spool import Spool
from servers import MQTT_BROKER, MQTT_KEEPALIVE_INTERVAL, MQTT_PORT


def update_display(message=None, color=None):
    try:
        from display import close_display, display_message
        if message is None:
            close_display()
        else:
            display_message(message, color=color)
    except Exception as error:
        logging.warning("LCD unavailable: %s", error)


BLUE = (0, 0, 255)
GREEN = (0, 128, 0)

logging.basicConfig(
    format="%(asctime)s.%(msecs)03d %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S")

room_id = os.environ.get("ROOM_ID", socket.gethostname())

shutdown_event = asyncio.Event()


def handle_signal(sig, frame):
    logging.info(f"\nReceived signal {sig}, initiating shutdown...")
    shutdown_event.set()


async def main():
    update_display("Starting...", color=BLUE)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)


    queue = Spool("enviro")
    delivery = StationDelivery(queue)
    try:
        update_display("Running", color=GREEN)
        await asyncio.gather(
            enviro_sensors(delivery, room_id, shutdown_event),
            proximity_sensor(delivery, room_id, shutdown_event),
            delivery.run(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE_INTERVAL, shutdown_event),
        )
    finally:
        shutdown_event.set()
        queue.close()


if __name__ == "__main__":
    logging.info("""main.py - Print readings from the enviro & beacons sensor.
        Press Ctrl+C to exit!
        """)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("KeyboardInterrupt caught, shutting down gracefully...")
    finally:
        update_display()
        logging.info("Script finished.")
