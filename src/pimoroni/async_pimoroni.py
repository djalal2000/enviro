import logging
import bme680
import asyncio
import json


SENSOR_TYPE = "pimoroni_BME680"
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
async def pimoroni_sensors(client, room_id,shutdown_event):
    logging.info("""async_pimoroni.py (async) - Publish BML680 temperature, pressure, humidity, and gas. to MQTT.""")

    # Initialize BME680 sensor
    try:
        sensor = bme680.BME680(bme680.I2C_ADDR_PRIMARY)
    except (RuntimeError, IOError) as e:
        logging.info(f"Could not initialize sensor at primary address: {e}. Trying secondary...")
        try:
            sensor = bme680.BME680(bme680.I2C_ADDR_SECONDARY)
        except (RuntimeError, IOError) as e2:
            logging.error(f"Error initializing sensor at secondary address: {e2}. Exiting.")
            return # Exit if sensor cannot be initialized

    # --- Sensor Configuration ---
    # Optional: Print calibration data
    logging.info('Calibration data:')
    for name in dir(sensor.calibration_data):
        if not name.startswith('_'):
            value = getattr(sensor.calibration_data, name)
            if isinstance(value, int):
                logging.info(f'{name}: {value}')

    # Set sensor parameters
    sensor.set_humidity_oversample(bme680.OS_2X)
    sensor.set_pressure_oversample(bme680.OS_4X)
    sensor.set_temperature_oversample(bme680.OS_8X)
    sensor.set_filter(bme680.FILTER_SIZE_3)
    sensor.set_gas_status(bme680.ENABLE_GAS_MEAS)

    # Optional: Print initial reading
    logging.info('\n\nInitial reading:')
    # It's good practice to get initial data before setting heater
    if sensor.get_sensor_data():
        for name in dir(sensor.data):
            if not name.startswith('_'):
                value = getattr(sensor.data, name)
                logging.info(f'{name}: {value}')
    else:
        logging.error("Could not get initial sensor data.")


    sensor.set_gas_heater_temperature(320)
    sensor.set_gas_heater_duration(150)
    sensor.select_gas_heater_profile(0)
    # --- End Sensor Configuration ---
    logging.info('\n\nPolling pimoroni sensors')
    try:
        while not shutdown_event.is_set():
            # Use asyncio.sleep for non-blocking delay
            try:
                logging.info(f"Next poll for sensor data in {TIMEOUT} seconds...")
                await asyncio.wait_for(shutdown_event.wait(), timeout=TIMEOUT)
                # If wait() completes, shutdown was triggered during sleep
                break # Exit loop if shutdown event is set
            except asyncio.TimeoutError:
                # Timeout occurred, continue loop normally
                pass
            
            # Sensor reading is synchronous
            if sensor.get_sensor_data():
                # Collect measurements
                temp = sensor.data.temperature
                hum = sensor.data.humidity
                pressure = sensor.data.pressure
                # Check heat_stable *before* accessing gas_resistance
                gas = sensor.data.gas_resistance if sensor.data.heat_stable else None

                temp_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "temperature" : temp}
                temp_payload = json.dumps(temp_reading, ensure_ascii=False)
                await client.publish(TEMP_TOPIC, temp_payload)

                hum_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "humidity" : hum}
                hum_payload = json.dumps(hum_reading, ensure_ascii=False)
                await client.publish(HUM_TOPIC, hum_payload)                

                pressure_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "pressure" : pressure}
                pressure_payload = json.dumps(pressure_reading, ensure_ascii=False)
                await client.publish(PRESSURE_TOPIC, pressure_payload)
                # Prepare gas reading only if heat is stable
                if gas is not None:
                    gas_reading = {"room_id" : room_id, "sensor_type" : SENSOR_TYPE, "air_quality" : round(float(gas), 2)}
                    gas_payload = json.dumps(gas_reading, ensure_ascii=False)
                    await client.publish(GAS_TOPIC, gas_payload)
                else:
                    logging.info("Gas reading not stable, skipping.")
            else:
                logging.error("Could not get sensor data.")
    except Exception as e:
        # Catch unexpected errors during the loop
        logging.error(f"Unexpected error polling pimoroni sensors: {e}")
    finally:
        logging.info("Exiting pimoroni polling loop.")