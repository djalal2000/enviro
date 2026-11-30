import adafruit_bme680
import asyncio
import json
import board

SENSOR_TYPE = "adafruit_BME680"
TEMP_TOPIC = "pemesa/temperature"
HUM_TOPIC = "pemesa/humidity"
PRESSURE_TOPIC = "pemesa/atmospheric_pressure"
GAS_TOPIC = "pemesa/air_quality"
TIMEOUT = 60

"""
Pour l'interprétation des données du capteur BME680, voir :
https://github.com/pimoroni/bme680-python
https://github.com/pimoroni/bme680-python/blob/main/examples/indoor-air-quality.py
https://learn.pimoroni.com/article/getting-started-with-bme680-breakout
"""
async def adafruit_bme680_sensors(client, room_id,shutdown_event):
    print("""async_adafuit_bme680.py (async) - Publish BML680 temperature, pressure, humidity, and gas. to MQTT.""")

    # Create sensor object, communicating over the board's default I2C bus
    i2c = board.I2C()   # uses board.SCL and board.SDA
    bme680 = adafruit_bme680.Adafruit_BME680_I2C(i2c)

    # change this to match the location's pressure (hPa) at sea level
    bme680.sea_level_pressure = 1013.25
    print('\n\nPolling adafruit bme680 sensors')
    try:
        while not shutdown_event.is_set():
            # Use asyncio.sleep for non-blocking delay
            try:
                print(f"Next poll for bme680 sensor data in {TIMEOUT} seconds...")
                await asyncio.wait_for(shutdown_event.wait(), timeout=TIMEOUT)
                # If wait() completes, shutdown was triggered during sleep
                break # Exit loop if shutdown event is set
            except asyncio.TimeoutError:
                # Timeout occurred, continue loop normally
                pass
            
            # Collect measurements
            temp =  bme680.temperature
            hum = bme680.relative_humidity
            pressure =  bme680.pressure
            gas = bme680.gas

            temp_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "temperature" : round(temp,2)}
            temp_payload = json.dumps(temp_reading, ensure_ascii=False)
            await client.publish(TEMP_TOPIC, temp_payload)

            hum_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "humidity" : round(hum, 2)}
            hum_payload = json.dumps(hum_reading, ensure_ascii=False)
            await client.publish(HUM_TOPIC, hum_payload)                

            pressure_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "pressure" : round(pressure,2)}
            pressure_payload = json.dumps(pressure_reading, ensure_ascii=False)
            await client.publish(PRESSURE_TOPIC, pressure_payload)
            # Prepare gas reading only if heat is stable
            if gas is not None:
                gas_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "air_quality" : round(float(gas), 2)}
                gas_payload = json.dumps(gas_reading, ensure_ascii=False)
                await client.publish(GAS_TOPIC, gas_payload)
            else:
                print("Gas reading not stable, skipping.")
    except Exception as e:
        # Catch unexpected errors during the loop
        print(f"Unexpected error polling pimoroni sensors: {e}")
    finally:
        print("Exiting pimoroni polling loop.")