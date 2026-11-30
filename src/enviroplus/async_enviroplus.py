import asyncio
import json
import logging
import time
import math

import st7735

from bme280 import BME280
from enviroplus.noise import Noise
from enviroplus import gas
from pms5003 import PMS5003, ReadTimeoutError

PRESURE_SENSOR_TYPE = "enviroplus_bme280"
HUMIDITY_SENSOR_TYPE = "enviroplus_bme280"
TEMPERATURE_SENSOR_TYPE = "enviroplus_bme280"
LIGHT_SENSOR_TYPE = "enviroplus_ltr559"
NOISE_SENSOR_TYPE = "enviroplus_noise"
GAS_SENSOR_TYPE = "enviroplus_MICS6814"
PARTICULATES_SENSOR_TYPE = "enviroplus_pms5003"

TEMP_TOPIC = "pemesa/temperature"
HUM_TOPIC = "pemesa/humidity"
PRESSURE_TOPIC = "pemesa/atmospheric_pressure"
LIGHT_TOPIC = "pemesa/light"
GAS_TOPIC = "pemesa/gas"
NOISE_TOPIC = "pemesa/noise"
PARTICULATES_TOPIC = "pemesa/particulates"

TIMEOUT = 60

async def enviro_sensors(client, room_id,shutdown_event):
    global gas, PMS5003
    
    def has_gas_sensor():
        """Check if the MICS6814 gas sensor is available."""
        try:
            logging.info("Checking for MICS6814 gas sensor...")
            readings = gas.read_all()
            logging.info("MICS6814 gas sensor found.")
            return gas
        except Exception as e:
            logging.error(f"Gas sensor not found: {e}")
            return None
        
    def has_particulates_sensor():
        """Check if the PMS5003 particulates sensor is available."""
        try:
            logging.info("Checking for PMS5003 particulates sensor...")
            pms5003 = PMS5003()
            time.sleep(1.0)  # Allow time for the sensor to initialize
            # Attempt to read from the sensor to verify it's working
            pms5003.read()
            logging.info("PMS5003 particulates sensor found.")
            return pms5003
        except Exception as e:
            logging.error(f"PMS5003 sensor not found: {e}")
            return None
        
        
    # Get the temperature of the CPU for compensation
    def get_cpu_temperature():
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            temp = f.read()
            temp = int(temp) / 1000.0
        return temp
             
    def get_temperature(bme280, cpu_temps, factor):
        """Get the temperature from the BME280 sensor."""
        cpu_temp = get_cpu_temperature()
        # Smooth out with some averaging to decrease jitter
        cpu_temps = cpu_temps[1:] + [cpu_temp]
        avg_cpu_temp = sum(cpu_temps) / float(len(cpu_temps))
        raw_temp = bme280.get_temperature()
        data = raw_temp - ((avg_cpu_temp - raw_temp) / factor)    
        return data       

    def get_noise(noise):
        """Get the noise profile from the Noise sensor."""
        low, mid, high, amp = noise.get_noise_profile()
        amp *= 64
        
        # Calculate dB SPL (Sound Pressure Level)
        if amp > 0:
            db = 20 * math.log10(amp)
        else:
            db = -float('inf')
        
        return db
    
    
    logging.info("""async_enviro.py (async) - Publish enviro temperature, pressure, humidity, light, noise (and gas). to MQTT.""")
    logging.info("Starting enviro sensors polling loop...")
    # BME280 temperature/pressure/humidity sensor
    try:
        bme280 = BME280()
    except Exception as e:
        logging.error(f"Failed to initialize BME280 sensor: {e}")
        return
    try:
        # Transitional fix for breaking change in LTR559
        from ltr559 import LTR559
        ltr559 = LTR559()
    except ImportError:
        import ltr559
        
    noise = Noise()
    gas_sensor = has_gas_sensor()
    particulates_sensor = has_particulates_sensor()

    #has_gas_sensor = True  # Assume gas sensor is available for now
       
   # Tuning factor for compensation. Decrease this number to adjust the
    # temperature down, and increase to adjust up    
    factor = 1.65
    cpu_temps = [get_cpu_temperature()] * 5
    db_values = []
    lux_values = []
    temp_values = []
    start_time = time.time()
    try:
        logging.info("Starting enviro sensors data collection loop...")
        while True:
            db = get_noise(noise)
            db_values.append(db)
            lux = ltr559.get_lux()
            lux_values.append(lux)
            temp_values.append(get_temperature(bme280, cpu_temps, factor))
            current_time = time.time()
            if current_time - start_time >= TIMEOUT:
                logging.info("Timeout reached, processing sensor data...")
                start_time = current_time
                # Calculate average values
                avg_db = sum(db_values) / len(db_values)
                avg_lux = sum(lux_values) / len(lux_values)
                avg_temp = sum(temp_values) / len(temp_values)
                # Remove values older than TIMEOUT seconds
                lux_values = []
                db_values = []
                temp_values = []
                # Collect stable measurements
                hum = bme280.get_humidity()
                pressure =  bme280.get_pressure()
                
                if gas_sensor is not None:
                    readings = gas.read_all()
                    gas_reading = { "room_id" : room_id, "sensor_type" : GAS_SENSOR_TYPE, "nh3" : round(readings.nh3, 2), "oxidising" : round(readings.oxidising, 2), "reducing" : round(readings.reducing, 2) }
                    gas_payload = json.dumps(gas_reading, ensure_ascii=False)
                    await client.publish(GAS_TOPIC, gas_payload)
  
                if particulates_sensor is not None:
                    try:
                        particulates = particulates_sensor.read()
                        # Create a dictionary with clear keys for the sensor data
                        particulates_reading = {
                            "room_id" : room_id, 
                            "sensor_type" : PARTICULATES_SENSOR_TYPE,
                            # Standard condition concentrations (µg/m³)
                            "pm1.0_standard": particulates.data[0],  # PM1.0 in standard conditions
                            "pm2.5_standard": particulates.data[1],  # PM2.5 in standard conditions
                            "pm10_standard": particulates.data[2],   # PM10 in standard conditions
                            
                            # Atmospheric environment concentrations (µg/m³)
                            "pm1.0_atmospheric": particulates.data[3],  # PM1.0 in atmospheric conditions
                            "pm2.5_atmospheric": particulates.data[4],  # PM2.5 in atmospheric conditions
                            "pm10_atmospheric": particulates.data[5],   # PM10 in atmospheric conditions
                            
                            # Particle counts per 0.1L of air
                            "particles_0.3um": particulates.data[6],   # Particles >0.3µm
                            "particles_0.5um": particulates.data[7],   # Particles >0.5µm
                            "particles_1.0um": particulates.data[8],   # Particles >1.0µm
                            "particles_2.5um": particulates.data[9],   # Particles >2.5µm
                            "particles_5.0um": particulates.data[10],  # Particles >5.0µm
                            "particles_10um": particulates.data[11],   # Particles >10µm
                        }
                        particulates_payload = json.dumps(particulates_reading, ensure_ascii=False)
                        await client.publish(PARTICULATES_TOPIC, particulates_payload)
                    except ReadTimeoutError:
                        logging.info("PMS5003 read timeout, skipping particulates data.")
                
                temp_reading = {"room_id" : room_id, "sensor_type" : TEMPERATURE_SENSOR_TYPE, "temperature" : round(avg_temp,2)}
                temp_payload = json.dumps(temp_reading, ensure_ascii=False)
                await client.publish(TEMP_TOPIC, temp_payload)

                hum_reading = {"room_id" : room_id, "sensor_type" : HUMIDITY_SENSOR_TYPE, "humidity" : round(hum, 2)}
                hum_payload = json.dumps(hum_reading, ensure_ascii=False)
                await client.publish(HUM_TOPIC, hum_payload)                

                pressure_reading = {"room_id" : room_id, "sensor_type" : PRESURE_SENSOR_TYPE, "pressure" : round(pressure,2)}
                pressure_payload = json.dumps(pressure_reading, ensure_ascii=False)
                await client.publish(PRESSURE_TOPIC, pressure_payload)
                
                lux_reading = {"room_id" : room_id, "sensor_type" : LIGHT_SENSOR_TYPE, "light" : round(avg_lux, 2)}
                lux_payload = json.dumps(lux_reading, ensure_ascii=False)
                await client.publish(LIGHT_TOPIC, lux_payload)
                
                noise_reading = {"room_id" : room_id, "sensor_type" : NOISE_SENSOR_TYPE, "noise" : round(avg_db, 2)}
                noise_payload = json.dumps(noise_reading, ensure_ascii=False)
                await client.publish(NOISE_TOPIC, noise_payload)
                    
                logging.info(f"Next poll for enviro sensor data in {TIMEOUT} seconds...")

            # Use asyncio.sleep for non-blocking delay
            try:
                await asyncio.wait_for(shutdown_event.wait(), timeout=1/1000)  # Wait for shutdown event with a short timeout
                # If wait() completes, shutdown was triggered during sleep
                break # Exit loop if shutdown event is set
            except asyncio.TimeoutError:
                # Timeout occurred, continue loop normally
                pass
    except Exception as e:
        # Catch unexpected errors during the loop
        logging.error(f"Unexpected error polling enviro sensors: {e}")
    finally:
        logging.info("Exiting enviro polling loop.")