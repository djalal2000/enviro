import sys
import os
import logging
import json
from datetime import datetime, timezone
import uuid
import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # Adjust path to import from parent directory
from servers import * # Importing the servers module for MQTT broker and influxdb configuration

logging.basicConfig(
    format="%(asctime)s.%(msecs)03d %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S")


# MQTT settings
MQTT_TOPIC = "pemesa/+"  # Replace with your topic
MQTT_CLIENT_ID = f"pemesa_proxy_{uuid.uuid4()}"

def gas_to_influxdb(data):
    """ Formate les données de gaz reçues via mqtt pour InfluxDB
    Args:
        data : Les données de gaz reçues via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour les données de gaz
    """
    # Create an InfluxDB point
    point = Point("gas") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("nh3", float(data["nh3"])) \
        .field("oxidising", float(data["oxidising"])) \
        .field("reducing", float(data["reducing"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"

def particulates_to_influxdb(data):
    """ Formate les données de particules reçues via mqtt pour InfluxDB
    Args:
        data : Les données de particules reçues via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour les données de particules
    """
    # Create an InfluxDB point
    point = Point("particulates") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("pm1.0_standard", int(data["pm1.0_standard"])) \
        .field("pm2.5_standard", int(data["pm2.5_standard"])) \
        .field("pm10_standard", int(data["pm10_standard"])) \
        .field("pm1.0_atmospheric", int(data["pm1.0_atmospheric"])) \
        .field("pm2.5_atmospheric", int(data["pm2.5_atmospheric"])) \
        .field("pm10_atmospheric", int(data["pm10_atmospheric"])) \
        .field("particles_0.3um", int(data["particles_0.3um"])) \
        .field("particles_0.5um", int(data["particles_0.5um"])) \
        .field("particles_1.0um", int(data["particles_1.0um"])) \
        .field("particles_2.5um", int(data["particles_2.5um"])) \
        .field("particles_5.0um", int(data["particles_5.0um"])) \
        .field("particles_10um", int(data["particles_10um"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"

def air_quality_to_influxdb(data):
    """ Formate la qualité de l'air reçue via mqtt pour InfluxDB
    Args:
        data : La qualité de l'air cd reçue via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour la température
    """
    # Create an InfluxDB point
    point = Point("air_quality") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("air_quality", int(data["air_quality"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"

def pressure_to_influxdb(data):
    """ Formate la température reçue via mqtt pour InfluxDB
    Args:
        data : La température reçue via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour la température
    """
    # Create an InfluxDB point
    point = Point("atmospheric_pressure") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("pressure", float(data["pressure"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"

def temperature_to_influxdb(data):
    """ Formate la température reçue via mqtt pour InfluxDB
    Args:
        data : La température reçue via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour la température
    """
    # Create an InfluxDB point
    point = Point("temperature") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("temperature", int(data["temperature"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"

def humidity_to_influxdb(data):
    """ Formate l'humidité reçue via mqtt pour InfluxDB
    Args:
        data : l'humidité  reçue via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour l'humidité
    """
    # Create an InfluxDB point
    point = Point("humidity") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("humidity", int(data["humidity"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"

def light_to_influxdb(data):
    """ Formate l'intensité lumineuse reçue via mqtt pour InfluxDB
    Args:
        data : l'intensité lumineuse reçue via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour l'intensité lumineuse
    """
    # Create an InfluxDB point
    point = Point("light") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("light", int(data["light"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"

def noise_to_influxdb(data):
    """ Formate l'intensité sonore reçue via mqtt pour InfluxDB
    Args:
        data : l'intensité sonore reçue via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour l'intensité sonore
    """
    # Create an InfluxDB point
    point = Point("noise") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("noise", int(data["noise"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "environment"


def proximity_to_influxdb(data):
    """ Formate la proximité reçue via mqtt pour InfluxDB
    Args:
        data : La proximité reçue via mqtt
    Returns:
        Point: Un point InfluxDB formaté
        le nom du bucket pour la proximité
    """
    # Create an InfluxDB point
    point = Point("proximity") \
        .tag("room_id", data["room_id"]) \
        .tag("person_id", data["person_id"]) \
        .field("RSSI", int(data["RSSI"])) \
        .time(datetime.now(timezone.utc), WritePrecision.NS)
    return point, "proximity"

# Callback when the client connects to the MQTT broker
def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        logging.info(f"Connected to MQTT broker {MQTT_BROKER} on port {MQTT_PORT}")
        client.subscribe(MQTT_TOPIC)
    else:
        logging.error(f"Connection failed with code {rc}")

# Callback when a message is received from the MQTT broker
def on_message(client, userdata, msg):
    try:
        # Decode the payload
        payload = msg.payload.decode("utf-8")
        logging.info(f"Received message on topic {msg.topic}: {payload}")

        # Parse the JSON payload (assuming the payload is JSON)
        data = json.loads(payload)
        formatter = formatters.get(msg.topic)
        if formatter is None:
            logging.info(f"No formatter found for topic {msg.topic}")
            return

        point, bucket = formatter(data)

        # Write to InfluxDB
        write_api.write(bucket, INFLUXDB_ORG, point)
        logging.info("Data written to InfluxDB")

    except Exception as e:
        logging.error(f"Error processing message: {e}")

# Les formateurs pour influxdb
# Clé : le topic mqtt
# Valeur : la fonction de formatage
formatters = {
    "pemesa/temperature": temperature_to_influxdb,
    "pemesa/proximity": proximity_to_influxdb,
    "pemesa/humidity": humidity_to_influxdb,
    "pemesa/light": light_to_influxdb,
    "pemesa/noise": noise_to_influxdb,
    "pemesa/atmospheric_pressure": pressure_to_influxdb,
    "pemesa/air_quality": air_quality_to_influxdb,
    "pemesa/gas": gas_to_influxdb,
    "pemesa/particulates": particulates_to_influxdb,
}

# Set up InfluxDB client

try:
    influxdb_client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
    write_api = influxdb_client.write_api(write_options=SYNCHRONOUS)
    logging.info(f"Connected to InfluxDB at {INFLUXDB_URL}")
except Exception as e:
    logging.error(f"Failed to connect to InfluxDB: {e}")
    sys.exit(1)


# Set up MQTT client
mqtt_client = mqtt.Client(client_id=MQTT_CLIENT_ID, callback_api_version=mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5)
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

# Connect to MQTT broker
try:
    mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
except Exception as e:
    logging.error(f"Failed to connect to MQTT broker: {e}")
    sys.exit(1)

# Start the MQTT loop
try:
    mqtt_client.loop_forever()
except KeyboardInterrupt:
    logging.info("Disconnecting...")
    mqtt_client.disconnect()
    influxdb_client.close()
    logging.info("Disconnected")
