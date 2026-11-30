import json
from bleak import BleakScanner
from bleak.exc import BleakError
import asyncio
from beacons_config import known_beacons
import logging

# Seuil RSSI pour considerer une balise comme "proche" (en dBm)
RSSI_THRESHOLD = -90
TIMEOUT = 20
TOPIC = "pemesa/proximity"

async def scan_ble_proches(room_id):
    try:
        # Scanner pendant 4 secondes
        logging.info(f"Scanning beacons for {TIMEOUT} seconds...")
        devices = await BleakScanner.discover(timeout=TIMEOUT, return_adv=True)
        #print(f"Found {len(devices)} total device(s).\n")        
        proches = []
        for device, adv_data in devices.values():
            #print(f"Adress: {device.address}, RSSI: {adv_data.rssi}")
            device_name = known_beacons.get(device.address)
            # Vérifier si le RSSI est supérieur au seuil et si le nom de la balise est dans la liste
            # des balises à surveiller
            if adv_data.rssi > RSSI_THRESHOLD and device_name is not None:
                balise = {"room_id" : room_id, "person_id" : device_name , "RSSI" : adv_data.rssi}
                # Ajouter la balise à la liste des balises proches
                proches.append(balise)
        return proches
    except BleakError as e:
        logging.error(f"Error scanning beacons : {e}")
        return []   

async def proximity_sensor(client, room_id, shutdown_event):
    logging.info("""location.py (async) - Scans for BLE devices and writes to MQTT.""") 
    #print(f"Beacons config : {known_beacons}")   
    while not shutdown_event.is_set():  # Continue tant que l'événement n'est pas déclenché
        proches = await scan_ble_proches(room_id)
        if proches:
            logging.info(f"Found {len(proches)} known beacon(s).\n")
            for balise in proches:
                payload = json.dumps(balise, ensure_ascii=False)
                logging.info(f"Detected: {payload}")
                # Publier les données sur le topic MQTT
                await client.publish(TOPIC, payload, qos=1) 
        else:
            logging.info("No known beacon detected.\n")
    logging.info("Exiting Location loop.")


