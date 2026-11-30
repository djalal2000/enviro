import asyncio
import json
import board
import adafruit_ltr390

SENSOR_TYPE = "adafruit_LTR390"
LIGHT_TOPIC = "pemesa/light"
TIMEOUT = 20

async def adafruit_ltr390_sensor(client, room_id,shutdown_event):
    print("""async_adafruit_ltr390.py (async) - Publish LTR390 light to MQTT.""")

    # Initialize BH1750 sensor
    i2c = board.I2C()  # Uses the default I2C bus
    sensor = adafruit_ltr390.LTR390(i2c)
    print('\n\nPolling light sensor')
    try:
        while not shutdown_event.is_set():
            try:
                print(f"Next poll for light in {TIMEOUT} seconds...")
                await asyncio.wait_for(shutdown_event.wait(), timeout=TIMEOUT)
                # If wait() completes, shutdown was triggered during sleep
                break # Exit loop if shutdown event is set
            except asyncio.TimeoutError:
                # Timeout occurred, continue loop normally
                pass

            # Sensor reading is synchronous
            light = sensor.light  # Get light level in lux
            if light is not None:
                light_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "light" : round(light, 2)}
                light_payload = json.dumps(light_reading, ensure_ascii=False)
                await client.publish(LIGHT_TOPIC, light_payload)
            else:
                print("Could not get light data.")
    except Exception as e:
        # Catch unexpected errors during the loop
        print(f"Unexpected error polling light sensor: {e}")
    finally:
        print("Exiting light polling loop.")