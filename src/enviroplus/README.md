# Proximity et enviroplus Capteurs envoyés à MQTT
## installation des dépendances
Suivre les [Instructions d'installation de l'environnement](https://learn.pimoroni.com/article/getting-started-with-enviro-plus) pour installer les dépendances nécessaires.

On utilise l'environnement virtuel `pimoroni`.

```bash
source ~/.virtualenvs/pimoroni/bin/activate
```
## démarrage proximité + capteurs enviroplus
```bash 
source ~/.virtualenvs/pimoroni/bin/activate
python3 main.py
```

## Démarrage automatique sans écran

Sur Raspberry Pi OS avec systemd, installer les dépendances des capteurs et du Bluetooth
pour le compte qui utilise la station. Depuis la racine du dépôt, avec ce même compte :

```bash
bash src/enviroplus/install-service.sh
sudo reboot
```

Le service démarre au prochain allumage, même sans connexion utilisateur. Le dossier du
projet et le compte peuvent porter le nom de votre choix. Relancer l'installation après
avoir déplacé le dossier. Configurer la reconnexion automatique du Wi-Fi sur la station.

La pièce prend par défaut le nom du Raspberry. Pour reprendre un identifiant ou des
réglages définis dans votre ancien profil de connexion, les reporter avant le redémarrage
dans `/etc/default/pemesa-enviro` (par exemple `ROOM_ID=bureau`). Conserver la même
valeur de `PEMESA_STATE_DIR` si vous avez personnalisé le dossier de la file d'attente.
Le service utilise Python de `~/.virtualenvs/pimoroni` s'il existe, puis le Python système.
Pour choisir un autre environnement, indiquer le chemin absolu de son interpréteur
avec `PEMESA_PYTHON` dans ce même fichier.

Si votre ancien profil lance une autre copie du projet, retirer cet ancien appel pour
éviter deux collecteurs. Pour consulter les messages du service avec le compte de la station :

```bash
journalctl -b -u "pemesa-enviro@$(id -un).service" -n 30 --no-pager
```
