# Collecte Enviro et Enviro+

Mise en service : installer d'abord le proxy, puis une station pilote. Sur les stations, utiliser Python 3.9 ou supérieur et aiomqtt 2.x dans l'environnement des capteurs. Vérifier la synchronisation UTC des Raspberry Pi. Les autres stations existantes peuvent continuer à publier avec l'ancien format.

Chaque station conserve ses mesures et ses détections dans SQLite, y compris au démarrage hors ligne. Le proxy confirme la réception sur `pemesa/ack/<reply_id>` après sa propre écriture en SQLite. Vérifier les autorisations MQTT de publication et d'abonnement à ces sujets en plus des sujets de mesures. Un ancien proxy ne confirme pas la réception. Le proxy réessaie les écritures InfluxDB après 30 secondes, avec le même horodatage et les mêmes tags. Les renvois d'un même événement produisent le même point dans InfluxDB.

Les deux services utilisent par défaut `~/.local/state/pemesa`. La variable `PEMESA_STATE_DIR` permet de choisir un répertoire persistant local accessible au compte qui lance le service. Conserver ce répertoire lors des redémarrages et surveiller l'espace disponible. Le nombre de lignes de la table `pending` dans `enviro.sqlite3` ou `proxy.sqlite3` indique le retard. Pour une sauvegarde à chaud, utiliser la commande SQLite `.backup`.

La fenêtre des moyennes reste de 60 secondes. Leur horodatage UTC correspond à la fin de la fenêtre. Les mesures instantanées reçoivent l'heure de lecture. Les anciens messages sans date reçoivent l'heure de réception. Dans InfluxDB, sélectionner les champs `temperature_precise`, `humidity_precise`, `light_precise`, `noise_precise` et `air_quality_precise` pour accéder aux décimales. Les anciens champs entiers restent disponibles pour les tableaux de bord existants. Les décimales historiques déjà perdues ne peuvent être reconstruites.

Sur la station pilote, vérifier au moins deux cycles, couper le Wi-Fi trois minutes puis vérifier les heures d'origine dans InfluxDB après reconnexion. Refaire le contrôle avec une base de test indisponible temporairement. Vérifier les registres de gaz et de particules sur la station équipée. L'absence de ces capteurs sur les Enviro standard est attendue.
