import logging
import asyncio
import json
import board
import adafruit_bh1750

SENSOR_TYPE = "adafruit_BH1750"
LIGHT_TOPIC = "pemesa/light"
TIMEOUT = 20

async def bh1750_sensor(client, room_id,shutdown_event):
    logging.info("""async_bh1750.py (async) - Publish BH1750 light to MQTT.""")

    # Initialize BH1750 sensor
    i2c = board.I2C()  # Uses the default I2C bus
    sensor = adafruit_bh1750.BH1750(i2c)
    try:
        while not shutdown_event.is_set():
            try:
                logging.info(f"Next poll for light in {TIMEOUT} seconds...")
                await asyncio.wait_for(shutdown_event.wait(), timeout=TIMEOUT)
                # If wait() completes, shutdown was triggered during sleep
                break # Exit loop if shutdown event is set
            except asyncio.TimeoutError:
                # Timeout occurred, continue loop normally
                pass

            # Sensor reading is synchronous
            light = sensor.lux  # Get light level in lux
            if light is not None:
                light_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "light" : round(light, 2)}
                light_payload = json.dumps(light_reading, ensure_ascii=False)
                await client.publish(LIGHT_TOPIC, light_payload)
            else:
                logging.error("Could not get light data.")
    except Exception as e:
        # Catch unexpected errors during the loop
        logging.error(f"Unexpected error polling light sensor: {e}")
    finally:
        logging.info("Exiting light polling loop.")