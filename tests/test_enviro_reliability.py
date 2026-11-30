"""Run with a local disposable Mosquitto on localhost:18883."""
import asyncio
from datetime import datetime, timedelta, timezone
import time
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import mock_open, patch

from aiomqtt import Client
import paho.mqtt.client as mqtt

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path[:0] = [str(SRC), str(SRC / "enviroplus")]
from async_enviroplus import Channel, devices, enviro_sensors
from delivery import StationDelivery
from spool import Spool

spec = importlib.util.spec_from_file_location("proxy", SRC / "mqttProxy/main.py")
proxy = importlib.util.module_from_spec(spec)
# Replace only the configuration module. Restoring all of sys.modules here
# would unload the InfluxDB client and create two distinct Point classes.
sys.modules["servers"] = SimpleNamespace(INFLUXDB_ORG="test", MQTT_BROKER="localhost", MQTT_PORT=18883)
try:
    spec.loader.exec_module(proxy)
finally:
    del sys.modules["servers"]


class Reliability(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        state = tempfile.TemporaryDirectory()
        self.addCleanup(state.cleanup)
        env = patch.dict(os.environ, PEMESA_STATE_DIR=state.name)
        env.start()
        self.addCleanup(env.stop)

    def test_temperature_history_and_zero_microphone_samples(self):
        bme_module = ModuleType("bme280")
        bme_module.BME280 = lambda: SimpleNamespace(get_temperature=lambda: 25.0)
        noise_module = ModuleType("enviroplus.noise")
        amplitude = iter([0.0, 1.0 / 64])
        noise_module.Noise = lambda: SimpleNamespace(get_noise_profile=lambda: (0,0,0,next(amplitude)))
        cpu = [30, 35, 40, 45, 50, 55]
        streams = [mock_open(read_data=str(value * 1000)).return_value for value in cpu]
        with patch.dict(sys.modules, {"bme280":bme_module, "enviroplus":ModuleType("enviroplus"),
                                      "enviroplus.noise":noise_module}), patch("builtins.open", side_effect=streams):
            fast, _ = devices()
            channels = {name:channel for name, _, channel in fast}
            readings = [channels["temperature"].read() for _ in cpu]
            self.assertAlmostEqual(readings[-1], 25 - (45 - 25) / 1.65)
            self.assertIsNone(channels["noise"].read())
            self.assertEqual(channels["noise"].read(), 0.0)

    async def test_sensor_failure_preserves_other_channels(self):
        def bad():
            raise OSError("disconnected")
        stop = asyncio.Event()
        frames = {}
        class Recorder:
            async def publish(self, topic, payload):
                frames[topic] = json.loads(payload)
                stop.set()
        channels = ([("light","ltr559",Channel("light",bad)),
                     ("temperature","bme280",Channel("temperature",lambda: 22.78))], [])
        with patch("async_enviroplus.devices", return_value=channels), patch("async_enviroplus.TIMEOUT", 0):
            await asyncio.wait_for(enviro_sensors(Recorder(), "Bureau", stop), 2)
        self.assertEqual(list(frames), ["pemesa/temperature"])
        self.assertEqual(frames["pemesa/temperature"]["temperature"], 22.78)

    async def test_delivery_survives_station_and_database_outages(self):
        station = Spool("enviro")
        delivery = StationDelivery(station)
        stamp = "2026-01-02T03:04:05.123456+00:00"
        await delivery.publish("pemesa/temperature", json.dumps(dict(
            room_id="Bureau", sensor_type="enviroplus_bme280", temperature=22.78, measured_at=stamp)))
        stop = asyncio.Event()
        task = asyncio.create_task(delivery.run("localhost", 1, 60, stop))
        await asyncio.sleep(.2)
        stop.set()
        await asyncio.wait_for(task, 2)
        station.close()
        station = Spool("enviro")
        self.addCleanup(station.close)
        self.assertIsNotNone(station.first())
        delivery = StationDelivery(station)
        # Deliver via a real broker. Run the proxy callback in the network thread,
        # with its own SQLite connection just as in the actual proxy.
        received = threading.Event()
        def receive(client, userdata, msg):
            queue = Spool("proxy")
            try:
                proxy.on_message(client, queue, msg)
            finally:
                queue.close()
            received.set()
        peer = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        peer.on_connect = proxy.on_connect
        peer.on_message = receive
        peer.connect("localhost", 18883)
        peer.loop_start()
        self.addCleanup(peer.loop_stop)
        self.addCleanup(peer.disconnect)
        stop = asyncio.Event()
        async def watch():
            while station.first():
                await asyncio.sleep(.05)
            stop.set()
        await asyncio.wait_for(asyncio.gather(delivery.run("localhost",18883,60,stop), watch()), 22)
        self.assertTrue(received.is_set())
        worker_stop = threading.Event()
        class Offline:
            def write(self, *args):
                worker_stop.set()
                raise OSError("database unavailable")
        await asyncio.to_thread(proxy.drain, Offline(), worker_stop)
        recovered = Spool("proxy")
        self.addCleanup(recovered.close)
        count = recovered.db.execute("SELECT COUNT(*) FROM pending").fetchone()[0]
        self.assertGreaterEqual(count, 1)
        # Advance the retry deadline without a 30-second test delay.
        with recovered.db:
            recovered.db.execute("UPDATE pending SET available=0")
        lines = []
        worker_stop.clear()
        class Online:
            def write(self, bucket, org, point):
                lines.append(point.to_line_protocol())
                worker_stop.set()
        await asyncio.to_thread(proxy.drain, Online(), worker_stop)
        self.assertIn("temperature_precise=22.78", lines[0])
        self.assertIn("temperature=22i", lines[0])
        self.assertTrue(lines[0].endswith(" 1767323045123456000"))
        self.assertIsNone(recovered.first())

    @unittest.skipUnless(os.environ.get("PEMESA_TEST_INFLUX"), "requires disposable InfluxDB")
    def test_replay_into_existing_integer_series(self):
        from influxdb_client import InfluxDBClient, Point, WritePrecision
        from influxdb_client.client.write_api import SYNCHRONOUS
        now = datetime.now(timezone.utc) - timedelta(seconds=2)
        stamp = now.isoformat()
        data = dict(room_id="Bureau", sensor_type="test", measured_at=stamp, temperature=22.78)
        point, bucket = proxy.temperature_to_influxdb(data)
        with InfluxDBClient(url="http://localhost:8086", token="ephemeral-runner-token", org="test") as db:
            writer = db.write_api(write_options=SYNCHRONOUS)
            old = (Point("temperature").tag("room_id","Bureau").tag("sensor_type","test")
                   .field("temperature",21).time(now - timedelta(minutes=10), WritePrecision.NS))
            writer.write(bucket, "test", old)
            writer.write(bucket, "test", point)
            writer.write(bucket, "test", point)
            for _ in range(20):
                tables = db.query_api().query('''from(bucket:"environment")
                    |> range(start:-5m)
                    |> filter(fn:(r) => r._measurement == "temperature" and r.room_id == "Bureau")''')
                records = [record for table in tables for record in table.records]
                if records:
                    break
                time.sleep(0.25)
            self.assertEqual(len(records), 2)
            self.assertEqual({r.get_field(): r.get_value() for r in records},
                             {"temperature":22, "temperature_precise":22.78})
            self.assertTrue(all(r.get_time() == datetime.fromisoformat(stamp) for r in records))

    def test_legacy_and_invalid_messages(self):
        queue = Spool("proxy")
        self.addCleanup(queue.close)
        for payload in [b"{}", b"invalid", b'{"temperature":"NaN"}']:
            proxy.on_message(None,queue,SimpleNamespace(topic="pemesa/temperature",payload=payload))
        self.assertIsNone(queue.first())
        proxy.on_message(None,queue,SimpleNamespace(topic="pemesa/humidity",payload=
            b'{"room_id":"Bureau","sensor_type":"test","humidity":51.25}'))
        _, _, payload = queue.first()
        data = json.loads(payload)
        self.assertIsNotNone(datetime.fromisoformat(data["measured_at"]).tzinfo)
        point, _ = proxy.humidity_to_influxdb(data)
        self.assertIn("humidity_precise=51.25", point.to_line_protocol())


if __name__ == "__main__":
    unittest.main()
