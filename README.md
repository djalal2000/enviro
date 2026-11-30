## Configuration du réseau local

A mettre dans le fichier .bash_profile

```bash
nmcli dev wifi list
nmcli dev wifi connect "AGIR_RESIDENT" password "@gir-2023"
```

Autre possibilité (marche pas ?) Ajouter dans /etc/wpa_supplicant/wpa_supplicant.conf :

```
network={
        ssid="AGIR_RESIDENT"
        psk="@gir-2023"
        key_mgmt=WPA-PSK
}
```

Pour suivre les données envoyées par les capteurs :

```bash
mosquitto_sub -h mqtt1.chl2.connected-health.fr -t "pemesa/#" -v
```

