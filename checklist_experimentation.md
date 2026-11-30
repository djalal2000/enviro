# Check-list d’expérimentation – Projet PEMESA  

Cette check-list décrit les étapes à suivre **avant**, **pendant** et **après** une expérimentation de collecte de données effectuée dans le cadre du projet PEMESA.  

---

## I. AVANT L’EXPÉRIMENTATION  

### 📦 Matériel à emporter  
- [ ] Montres connectées (⚡ chargées à 100%)  
- [ ] Smartphones (⚡ chargés et avec application PEMESA installée)  
- [ ] Raspberry Pi (Enviro, Pimoroni, etc.) avec carte SD fonctionnelle  
- [ ] Beacons (⚡ piles vérifiées)  
- [ ] Ordinateur portable avec accès au serveur `pemesa.local`  
- [ ] Chargeurs et câbles USB pour tous les appareils  
- [ ] Multiprises et rallonges  

---

### 📋 Coordination et logistique  
- [ ] Identifier et informer les participants à l’expérimentation  
- [ ] Collecter et consigner les informations suivantes :  
  - Nom, prénom  
  - Date de naissance  
  - Années d’expérience  
  - Planning de travail de la semaine  

---

### 🛠 Préparation technique  

#### 📶 Vérifier la connectivité réseau (Wi-Fi)   
```bash
# Lister les réseaux disponibles
nmcli dev wifi list

# Se connecter au Wi-Fi de l’EHPAD
nmcli dev wifi connect "AGIR_RESIDENT" password "@gir-2023"
```

#### 📡 Vérifier la connectivité MQTT des Raspberry Pi
```bash
# S'abonner au broker MQTT et afficher les messages en direct
mosquitto_sub -h mqtt1.chl2.connected-health.fr -t "pemesa/#" -v
```

#### 🔄 Lancer le proxy
```bash
python3 src/mqttProxy/main.py
```

- [ ] Connecter chaque montre au smartphone correspondant (Bluetooth actif)  
- [ ] Installer et brancher les Raspberry Pi dans les pièces prévues  
- [ ] Allumer les beacons et vérifier leur visibilité dans l’application  
- [ ] Vérifier l’accessibilité au serveur `chl2.connected-health.fr`  
- [ ] Vider la base de données InfluxDB avant de commencer  
- [ ] Demander aux participants de porter les montres  

---

## II. PENDANT L’EXPÉRIMENTATION  

### 📡 Suivi en temps réel  
- [ ] Vérifier que les smartphones ↔ montres restent connectés en Bluetooth  
- [ ] Vérifier la remontée des données sur le serveur en temps réel  
- [ ] Contrôler régulièrement le niveau de batterie des appareils  

---

### 👀 Observations et traçabilité  
- [ ] Noter toute anomalie :  
  - Déconnexion d’un appareil  
  - Batterie faible  
  - Capteur défectueux  
- [ ] Étiqueter dans l’application les gestes pénibles observés  

---

## III. APRÈS L’EXPÉRIMENTATION  

### 💾 Chargement des données dans InfluxDB  
- [ ] Mettre à jour le fichier `src/metadata/session_start.txt` à chaque nouvelle session de collecte.  
- [ ] Soumettre ces informations au bucket **metadata** via le line protocole d’InfluxDB.  

---

#### 1️⃣ Définir les sujets suivis dans la session  
⚠️ Doit correspondre à la configuration des beacons (`beacons_config.py`).  
```bash
subject,session_id=id_1,person_id=AS1,jobTitle=AS/ASH,gender=H/F comment="Sujet1",birthYear=YYYY,seniority=X
subject,session_id=id_2,person_id=AS2,jobTitle=AS/ASH,gender=H/F comment="Sujet2",birthYear=YYYY,seniority=X
```

#### 2️⃣ Définir les pièces où sont les capteurs  
⚠️ Doit correspondre à la configuration des Raspberry Pi (hostname ou variable d’environnement).  
```bash
room,session_id=id_1,room_id=room01 type="Chambre 1",comment="Commentaire1"
room,session_id=id_2,room_id=room02 type="Chambre 2",comment="Commentaire2"
```

#### 3️⃣ Définir l’emploi du temps des sujets (semaine précédente)  
```bash
schedule,session_id=id_de_session,person_id=AS1,day=2023-10-01 start="07:20",end="12:00"
schedule,session_id=id_de_session,person_id=AS2,day=2023-10-02 start="07:20",end="12:00"
```

#### 4️⃣ Informations sur les patients (niveau GIR)  
```bash
patient,session_id=id_de_session,room_id=patient_room01 gir=4
patient,session_id=id_de_session,room_id=patient_room02 gir=3
```

---

## ⚙️ Configuration et dépannage des Raspberry Pi  

### 1️⃣ Vérifier / modifier la configuration de la pièce (`ROOM_ID`)
```bash
# Ouvrir le fichier de configuration
nano .bash_profile

# Exemple : définir la pièce
ROOM_ID=room04
```
```bash
# Recharger la configuration
source .bash_profile
sudo reboot
```

### 2️⃣ Se placer dans le répertoire du projet
```bash
cd ~/pemesaEHPAD
```

### 3️⃣ Réinitialiser `servers.py` (connexion au broker MQTT)
```bash
git restore src/servers.py
```
👉 Si la commande échoue :  
```bash
git stash src/servers.py
```
👉 En dernier recours : modifier manuellement `src/servers.py` pour vérifier :  
```python
MQTT_BROKER = "mqtt1.chl2.connected-health.fr"
```

---

## ⌚ Intégration des données Galaxy Watch  

### 1️⃣ Exporter les données depuis la montre  
- [ ] Utiliser l’application **Samsung Health** sur le smartphone.  
- [ ] Exporter les données de la session.  
- [ ] Copier les fichiers exportés dans un sous-dossier :  
```bash
samsung_watch_data/<nom_session>/
```

### 2️⃣ Préparer l’environnement Python  
```bash
python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### 3️⃣ Vérifier la configuration serveur  
Ouvrir le fichier `servers.py` et s’assurer des valeurs suivantes :  
```python
MQTT_BROKER = "mqtt1.chl2.connected-health.fr"
INFLUX_BUCKET = "watch_data"
```

### 4️⃣ Importer les données dans InfluxDB  
```bash
python3 import_all_data.py samsung_watch_data/<nom_session>/
```

### 5️⃣ Vérifier dans InfluxDB  
- [ ] Le bucket **watch_data** existe.  
 
