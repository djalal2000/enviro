"""Sample each Enviro channel independently and aggregate over one minute."""
import asyncio
from collections import deque
from datetime import datetime, timezone
import json
import logging
import math
import time

TIMEOUT = 60


class Channel:
    """Retry a failed device or read without stopping the other channels."""
    def __init__(self, name, reader):
        self.name = name
        self.reader = reader
        self.retry_at = 0

    def read(self):
        if time.monotonic() < self.retry_at:
            return None
        try:
            return self.reader()
        except Exception as error:
            self.retry_at = time.monotonic() + TIMEOUT
            logging.warning("%s unavailable; retry in %ss: %s", self.name, TIMEOUT, error)
            return None


def devices():
    from functools import lru_cache

    @lru_cache(maxsize=1)
    def bme():
        from bme280 import BME280
        return BME280()

    @lru_cache(maxsize=1)
    def light():
        try:
            from ltr559 import LTR559
        except ImportError:
            import ltr559
            return ltr559
        return LTR559()

    @lru_cache(maxsize=1)
    def microphone():
        from enviroplus.noise import Noise
        return Noise()

    @lru_cache(maxsize=1)
    def particles():
        from pms5003 import PMS5003
        return PMS5003()

    cpu_history = deque(maxlen=5)

    def temperature():
        with open("/sys/class/thermal/thermal_zone0/temp") as stream:
            cpu = int(stream.read()) / 1000
        raw = bme().get_temperature()
        cpu_history.append(cpu)
        return raw - (sum(cpu_history) / len(cpu_history) - raw) / 1.65

    def noise():
        amplitude = microphone().get_noise_profile()[3] * 64
        if amplitude > 0 and math.isfinite(amplitude):
            return 20 * math.log10(amplitude)
        return None

    def gas_values():
        from enviroplus import gas
        reading = gas.read_all()
        return {key: round(getattr(reading, key), 2) for key in ("nh3", "oxidising", "reducing")}

    def particulate_values():
        reading = particles().read().data
        keys = ("pm1.0_standard", "pm2.5_standard", "pm10_standard",
                "pm1.0_atmospheric", "pm2.5_atmospheric", "pm10_atmospheric",
                "particles_0.3um", "particles_0.5um", "particles_1.0um",
                "particles_2.5um", "particles_5.0um", "particles_10um")
        return {key: reading[index] for index, key in enumerate(keys)}

    fast = [
        ("temperature", "bme280", temperature),
        ("light", "ltr559", lambda: light().get_lux()),
        ("noise", "noise", noise),
    ]
    slow = [
        ("humidity", "bme280", lambda: {"humidity": round(bme().get_humidity(), 2)}),
        ("atmospheric_pressure", "bme280", lambda: {"pressure": round(bme().get_pressure(), 2)}),
        ("gas", "MICS6814", gas_values),
        ("particulates", "pms5003", particulate_values),
    ]
    return ([(name, sensor, Channel(name, reader)) for name, sensor, reader in fast],
            [(name, sensor, Channel(name, reader)) for name, sensor, reader in slow])


async def enviro_sensors(client, room_id, shutdown_event):
    fast, slow = devices()
    totals = {}
    deadline = time.monotonic() + TIMEOUT

    async def record(name, sensor, values, measured_at):
        data = dict(values, room_id=room_id, sensor_type="enviroplus_" + sensor,
                    measured_at=measured_at)
        await client.publish("pemesa/" + name, json.dumps(data, allow_nan=False))

    def sample():
        return [(name, sensor, channel.read()) for name, sensor, channel in fast]

    while not shutdown_event.is_set():
        for name, sensor, value in await asyncio.to_thread(sample):
            if value is not None and math.isfinite(value):
                total, count = totals.get((name, sensor), (0, 0))
                totals[name, sensor] = (total + value, count + 1)
        if time.monotonic() >= deadline:
            end = datetime.now(timezone.utc).isoformat()
            deadline = time.monotonic() + TIMEOUT
            for (name, sensor), (total, count) in totals.items():
                await record(name, sensor, {name: round(total / count, 2)}, end)
            totals.clear()
            for name, sensor, channel in slow:
                values = await asyncio.to_thread(channel.read)
                if values and all(math.isfinite(value) for value in values.values()):
                    await record(name, sensor, values, datetime.now(timezone.utc).isoformat())
        await asyncio.sleep(0.001)
