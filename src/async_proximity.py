import asyncio
import json
import logging

from bleak import BleakScanner
from bleak.exc import BleakError

from beacons_config import known_beacons

RSSI_THRESHOLD = -90  # dBm
TIMEOUT = 20
TOPIC = "pemesa/proximity"


async def scan_ble_proches(room_id):
    try:
        logging.info(f"Scanning beacons for {TIMEOUT} seconds...")
        devices = await BleakScanner.discover(timeout=TIMEOUT, return_adv=True)
        nearby = []
        for device, adv_data in devices.values():
            device_name = known_beacons.get(device.address)
            if adv_data.rssi > RSSI_THRESHOLD and device_name is not None:
                beacon = {"room_id": room_id, "person_id": device_name, "RSSI": adv_data.rssi}
                nearby.append(beacon)
        return nearby
    except BleakError as e:
        logging.error(f"Error scanning beacons : {e}")
        return []


async def proximity_sensor(client, room_id, shutdown_event):
    logging.info("""location.py (async) - Scans for BLE devices and writes to MQTT.""")
    while not shutdown_event.is_set():
        nearby = await scan_ble_proches(room_id)
        if nearby:
            logging.info(f"Found {len(nearby)} known beacon(s).\n")
            for beacon in nearby:
                payload = json.dumps(beacon, ensure_ascii=False)
                logging.info(f"Detected: {payload}")
                await client.publish(TOPIC, payload, qos=1)
        else:
            logging.info("No known beacon detected.\n")
    logging.info("Exiting Location loop.")
