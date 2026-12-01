import sys
import os
import logging
import json
from datetime import datetime, timezone
import uuid
import re
import threading
import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from spool import Spool
import servers

logging.basicConfig(
    format="%(asctime)s.%(msecs)03d %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S")


MQTT_TOPIC = "pemesa/+"
MQTT_CLIENT_ID = f"pemesa_proxy_{uuid.uuid4()}"


def gas_to_influxdb(data):
    point = Point("gas") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("nh3", float(data["nh3"])) \
        .field("oxidising", float(data["oxidising"])) \
        .field("reducing", float(data["reducing"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def particulates_to_influxdb(data):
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
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def air_quality_to_influxdb(data):
    point = Point("air_quality") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("air_quality", int(data["air_quality"])) \
        .field("air_quality_precise", float(data["air_quality"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def pressure_to_influxdb(data):
    point = Point("atmospheric_pressure") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("pressure", float(data["pressure"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def temperature_to_influxdb(data):
    # Keep the original integer field for existing InfluxDB series.
    point = Point("temperature") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("temperature", int(data["temperature"])) \
        .field("temperature_precise", float(data["temperature"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def humidity_to_influxdb(data):
    point = Point("humidity") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("humidity", int(data["humidity"])) \
        .field("humidity_precise", float(data["humidity"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def light_to_influxdb(data):
    point = Point("light") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("light", int(data["light"])) \
        .field("light_precise", float(data["light"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def noise_to_influxdb(data):
    point = Point("noise") \
        .tag("room_id", data["room_id"]) \
        .tag("sensor_type", data["sensor_type"]) \
        .field("noise", int(data["noise"])) \
        .field("noise_precise", float(data["noise"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "environment"


def proximity_to_influxdb(data):
    point = Point("proximity") \
        .tag("room_id", data["room_id"]) \
        .tag("person_id", data["person_id"]) \
        .field("RSSI", int(data["RSSI"])) \
        .time(data["measured_at"], WritePrecision.NS)
    return point, "proximity"


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        logging.info(f"Connected to MQTT broker {servers.MQTT_BROKER} on port {servers.MQTT_PORT}")
        client.subscribe(MQTT_TOPIC, qos=1)
    else:
        logging.error(f"Connection failed with code {rc}")


def on_message(client, userdata, msg):
    formatter = formatters.get(msg.topic)
    if formatter is None:
        return
    try:
        data = json.loads(msg.payload)
        stamp = data.get("measured_at")
        if stamp is None:
            measured = datetime.now(timezone.utc)
        else:
            measured = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if measured.tzinfo is None:
                raise ValueError("measured_at requires a timezone")
        data["measured_at"] = measured.astimezone(timezone.utc).isoformat()

        formatter(data)
        payload = json.dumps(data, allow_nan=False)
    except (ValueError, KeyError, TypeError, OverflowError, AttributeError) as error:
        logging.warning("Invalid measurement on %s: %s", msg.topic, error)
        return
    # Acknowledge only after the proxy has saved the measurement to disk.
    userdata.put(msg.topic, payload)
    event = data.get("event_id")
    reply = data.get("reply_id")
    if all(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{32}", value)
           for value in (event, reply)):
        client.publish("pemesa/ack/" + reply, event, qos=1)


def drain(write_api, stop):
    queue = Spool("proxy")
    try:
        while not stop.is_set():
            row = queue.first()
            if row is None:
                stop.wait(0.25)
                continue
            key, topic, payload = row
            data = json.loads(payload)
            point, bucket = formatters[topic](data)
            try:
                write_api.write(bucket, servers.INFLUXDB_ORG, point)
            except Exception as error:
                logging.warning("InfluxDB write deferred for %s: %s", topic, error)
                queue.defer(key)
                stop.wait(1)
            else:
                queue.remove(key)
                reading = topic.removeprefix("pemesa/")
                if reading == "temperature":
                    reading = f"temperature={data['temperature']} °C"
                logging.info("InfluxDB OK | pièce=%s | %s | mesurée à %s",
                             data["room_id"], reading, data["measured_at"])
    finally:
        queue.close()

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


def main():
    queue = Spool("proxy")
    stop = threading.Event()
    with InfluxDBClient(url=servers.INFLUXDB_URL, token=servers.INFLUXDB_TOKEN, org=servers.INFLUXDB_ORG) as influx:
        writer = influx.write_api(write_options=SYNCHRONOUS)
        client = mqtt.Client(client_id=MQTT_CLIENT_ID, userdata=queue,
                             callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                             protocol=mqtt.MQTTv5)
        client.on_connect = on_connect
        client.on_message = on_message
        worker = threading.Thread(target=drain, args=(writer, stop))
        worker.start()
        try:
            client.connect_async(servers.MQTT_BROKER, servers.MQTT_PORT, keepalive=60)
            client.loop_forever(retry_first_connection=True)
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            client.disconnect()
            worker.join()
            queue.close()


if __name__ == "__main__":
    main()
