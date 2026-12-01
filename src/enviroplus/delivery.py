import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone

from aiomqtt import Client, MqttError


class StationDelivery:
    def __init__(self, queue):
        self.queue = queue
        self.reply_id = uuid.uuid4().hex

    async def publish(self, topic, payload, qos=1):
        data = json.loads(payload)
        data.setdefault("measured_at", datetime.now(timezone.utc).isoformat())
        data["event_id"] = uuid.uuid4().hex
        self.queue.put(topic, json.dumps(data, allow_nan=False))

    async def forward(self, client, stop):
        reply_topic = "pemesa/ack/" + self.reply_id
        await client.subscribe(reply_topic, qos=1)
        messages = client.messages.__aiter__() if hasattr(client.messages, "__aiter__") else None
        if messages is None:
            raise RuntimeError("Enviro requires aiomqtt 2.x")
        while not stop.is_set():
            row = self.queue.first()
            if row is None:
                await asyncio.sleep(0.25)
                continue
            key, topic, payload = row
            data = json.loads(payload)
            data["reply_id"] = self.reply_id
            await client.publish(topic, json.dumps(data), qos=1)

            async def acknowledgment():
                async for message in messages:
                    if message.payload == data["event_id"].encode():
                        return
                raise MqttError("MQTT stream ended before acknowledgment")

            # Keep the queued event until the proxy confirms receipt.
            await asyncio.wait_for(acknowledgment(), timeout=10)
            self.queue.remove(key)

    async def run(self, host, port, keepalive, stop):
        while not stop.is_set():
            try:
                async with Client(host, port, keepalive=keepalive) as client:
                    await self.forward(client, stop)
            except (MqttError, OSError, asyncio.TimeoutError) as error:
                logging.warning("Delivery paused; measurements queued locally: %s", error)
                try:
                    await asyncio.wait_for(stop.wait(), 5)
                except asyncio.TimeoutError:
                    pass
