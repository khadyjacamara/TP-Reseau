# TP : Configuration et utilisation de VNC et noVNC

**Cours :** Services réseaux avancés
**Enseignant :** Dr GUEYE
**Établissement :** DGI-ESP / UCAD, L3 GLSI, 2026-2027
**Auteure :** Khadyja Camara (travail individuel)

---

## 1. Objectif et environnement

L'objectif du TP est de configurer un serveur VNC sur une machine Linux pour prendre le contrôle de son bureau à distance, puis de sécuriser la connexion avec un tunnel SSH et d'y accéder depuis un navigateur grâce à noVNC.

| Élément | Choix |
|---------|-------|
| Serveur VNC | Machine virtuelle Ubuntu 24.04 (VirtualBox), nom `dyjub`, utilisateur `khadyja` |
| Noyau utilisé | 6.14.0-36-generic |
| Serveur VNC installé | TigerVNC 1.13.1 |
| Bureau | XFCE 4.18 |
| Client VNC | RealVNC Viewer, sur le PC Windows (machine hôte) |

### État d'avancement

| Partie du TP | État |
|--------------|------|
| Partie 1 : installation et configuration du serveur VNC | Réalisée |
| Partie 2 : connexion depuis une machine cliente | Connexion établie, mais le bureau reste noir (voir section 7) |
| Partie 3 : tunnel SSH | Tunnel réalisé et vérifié dans les journaux, bureau toujours noir |
| noVNC : installation et lancement du proxy | Réalisés |
| noVNC : accès par le navigateur et tests | Non aboutis (voir section 7) |

---

## 2. Partie 1 : installation et configuration du serveur VNC

### 2.1 Adresse IP de la machine serveur

```bash
ip -4 -br a
```

L'interface `enp0s8` a l'adresse `172.20.10.6`. L'interface `enp0s3` est celle du mode NAT de VirtualBox.

![Adresses IP de la VM](images/01-ip-a.png)

### 2.2 Mise à jour de la machine

```bash
sudo apt update && sudo apt upgrade -y
```

La mise à jour a installé un nouveau noyau (`7.0.0-44-generic`) en plus de l'ancien (`6.14.0-36-generic`). Les deux apparaissent dans la dernière étape de la mise à jour. Le nouveau noyau a ensuite posé un problème au démarrage (voir section 7).

![Fin de la mise à jour](images/02-mise-a-jour.png)

### 2.3 Installation de TigerVNC et de XFCE

```bash
sudo apt install tigervnc-standalone-server -y
sudo apt install xfce4 xfce4-goodies -y
```

Vérification que les trois paquets sont bien installés :

```bash
apt list --installed 2>/dev/null | grep -E "^(tigervnc-standalone-server|xfce4|xfce4-goodies)/"
```

![Paquets installés](images/03-verification-install.png)

### 2.4 Initialisation du serveur VNC

Le premier lancement de `vncserver` crée le dossier `~/.vnc` et demande un mot de passe VNC. Ce dossier contient bien les fichiers `config`, `passwd` (le mot de passe) et `xstartup` (le script de démarrage du bureau). Aucune session n'était lancée à ce moment-là.

```bash
ls -a ~/.vnc
vncserver -list
```

![État de VNC avant la configuration](images/04-etat-vnc.png)

### 2.5 Fichier de démarrage `xstartup`

Comme dans l'énoncé, j'ai édité le fichier pour lancer XFCE :

```bash
nano ~/.vnc/xstartup
```

Contenu :

```bash
#!/bin/bash
xrdb $HOME/.Xresources
startxfce4 &
```

![Fichier xstartup dans nano](images/05-xstartup-nano.png)

Puis j'ai rendu le script exécutable :

```bash
chmod +x ~/.vnc/xstartup
```

![Commande chmod](images/06-chmod.png)

### 2.6 Lancement du serveur VNC

L'énoncé utilise l'écran `:1` (port 5901). Sur ma machine, l'écran `:1` était déjà occupé (message « A X11 server is already running for display :1 »). J'ai donc utilisé l'écran **`:2`**, qui correspond au port **5902**. Le principe est identique.

```bash
sudo rm -f /tmp/.X2-lock /tmp/.X11-unix/X2
vncserver :2
```

Le serveur répond : `New Xtigervnc server 'dyjub:2 (khadyja)' on port 5902 for display :2`.

![Lancement du serveur VNC sur l'écran :2](images/07-vncserver-list.png)

### 2.7 Adaptations du fichier `xstartup`

Au premier essai, XFCE se fermait aussitôt (message « startxfce4 cleanly exited too early »). J'ai donc modifié le script de démarrage pour que XFCE ait son propre bus de communication et ne se mélange pas avec le bureau normal de la machine :

```bash
#!/bin/sh
unset SESSION_MANAGER
unset DBUS_SESSION_BUS_ADDRESS
unset WAYLAND_DISPLAY
export XDG_SESSION_TYPE=x11
export DISPLAY=:2
export XAUTHORITY="$HOME/.Xauthority"
exec dbus-launch --exit-with-session startxfce4
```

J'ai aussi supprimé les anciennes sessions enregistrées (`rm -rf ~/.cache/sessions`) et relancé le serveur avec l'option qui autorise les connexions venant du réseau :

```bash
vncserver -kill :2
vncserver -localhost no :2
```

---

## 3. Partie 2 : connexion depuis le PC Windows

J'ai installé **RealVNC Viewer** sur le PC Windows (machine hôte) et saisi l'adresse du serveur suivie du numéro d'écran : `172.20.10.6:2`.

RealVNC prévient que la connexion n'est pas chiffrée. C'est normal : le chiffrement est ajouté dans la partie 3 avec le tunnel SSH.

![Alerte de connexion non chiffrée](images/08-alerte-chiffrement.png)

Après avoir saisi le mot de passe VNC, la connexion s'établit (le titre de la fenêtre indique `dyjub:2 (khadyja)`), mais la fenêtre n'affiche **qu'un écran noir avec un petit curseur** : le bureau XFCE n'apparaît pas (voir section 7).

![RealVNC connecté, écran noir](images/09-ecran-noir-realvnc.png)

---

## 4. Partie 3 : sécurisation avec un tunnel SSH

### 4.1 Tunnel SSH direct

Depuis PowerShell sur le PC Windows, j'ai créé un tunnel entre le port 5902 du PC et celui du serveur :

```powershell
ssh -L 5902:localhost:5902 khadyja@172.20.10.6
```

La connexion SSH fonctionne.

![Tunnel SSH vers 172.20.10.6](images/10-tunnel-ssh-direct.png)

### 4.2 Redirection de ports de VirtualBox

L'adresse IP de la machine virtuelle change selon le réseau Wi-Fi utilisé (elle est passée de `172.20.10.6` à `192.168.1.27`), ce qui rendait la connexion impossible (RealVNC affichait « Expiration du délai d'attente de la réponse de l'ordinateur »). Pour ne plus dépendre du réseau, j'ai configuré le réseau de la VM en **NAT** avec deux règles de redirection de ports :

| Nom | Protocole | IP hôte | Port hôte | Port invité |
|-----|-----------|---------|-----------|-------------|
| ssh | TCP | 127.0.0.1 | 2222 | 22 |
| vnc | TCP | 127.0.0.1 | 5902 | 5902 |

![Règles de redirection de ports](images/11-redirection-ports.png)

Le PC accède alors à la VM par `localhost`.

### 4.3 Connexion de RealVNC par `localhost`

![RealVNC avec localhost:5902](images/12-realvnc-localhost.png)

![Alerte de non-chiffrement pour localhost:5902](images/13-alerte-localhost.png)

### 4.4 Tunnel SSH via la redirection

```powershell
ssh -p 2222 -L 5903:localhost:5902 khadyja@localhost
```

Le tunnel est établi : le port 5903 du PC est relié au port 5902 de la VM à travers SSH.

![Tunnel SSH sur le port 2222](images/14-tunnel-ssh-port-2222.png)

La fenêtre RealVNC ouverte montre de nouveau un écran noir :

![Écran noir dans RealVNC](images/15-ecran-noir-tunnel.png)

### 4.5 Vérification dans les journaux SSH

Sur la VM, j'ai consulté les journaux du service SSH :

```bash
sudo journalctl -u ssh -n 20 --no-pager
```

On y voit la ligne `Accepted publickey for khadyja from 10.0.2.2` : la connexion SSH est bien arrivée du PC hôte (l'adresse `10.0.2.2` est celle de l'hôte vue depuis une VM en NAT). Le tunnel est donc bien passé par SSH.

![Journaux SSH](images/16-journaux-ssh.png)

---

## 5. TP noVNC

### 5.1 Installation de noVNC

```bash
sudo apt install git -y
cd /opt
sudo git clone https://github.com/novnc/noVNC.git
```

![Clonage de noVNC](images/17-git-clone-novnc.png)

```bash
cd /opt/noVNC
ls
```

![Contenu du dossier noVNC](images/18-novnc-ls.png)

### 5.2 Installation de Websockify

L'énoncé propose `sudo pip3 install websockify`. Sur Ubuntu 24.04, `pip` ne permet plus d'installer des paquets pour tout le système. J'ai donc utilisé le paquet fourni par Ubuntu :

```bash
sudo apt install websockify -y
```

![Installation de websockify](images/19-install-websockify.png)

### 5.3 Lancement de noVNC

La session VNC étant lancée sur l'écran `:2` (port 5902), j'ai indiqué ce port au proxy :

```bash
cd /opt/noVNC
./utils/novnc_proxy --vnc localhost:5902
```

Le proxy démarre bien : il écoute sur le port **6080** et redirige vers `localhost:5902`.

![Proxy noVNC lancé](images/20-novnc-proxy.png)

### 5.4 Accès par le navigateur

L'adresse à ouvrir est `http://adresse_de_la_VM:6080/vnc.html`. La page du navigateur ne s'affiche pas correctement (voir section 7). Les étapes suivantes n'ont donc pas pu être validées : tunnel SSH vers le port 6080 et tests de fonctionnement.

### 5.5 Stabilité du service

Le test de redémarrage de la machine n'a pas été réalisé. Sans service dédié (par exemple un service `systemd`), VNC et noVNC ne redémarrent pas tout seuls : il faut relancer `vncserver` et `novnc_proxy` à la main.

### 5.6 Questions de réflexion

**Quelle est l'utilité de Websockify dans l'architecture de noVNC ?**
Un navigateur ne sait pas ouvrir de connexion réseau « brute » (TCP) comme le fait un client VNC : il ne parle que HTTP et WebSocket. Websockify sert de traducteur : il reçoit les connexions WebSocket du navigateur et les transmet au serveur VNC en TCP, et inversement.

**Quelles sont les différences entre noVNC et les clients VNC standards ?**
noVNC est un client écrit en HTML/JavaScript qui s'exécute dans le navigateur : rien à installer côté client, et il fonctionne sur tous les systèmes. Un client standard (RealVNC Viewer, TigerVNC Viewer, Remmina) est un programme installé sur la machine, qui parle directement le protocole VNC.

**Quels sont les avantages et inconvénients de noVNC par rapport à une application VNC native ?**

- Avantages : aucune installation, accès depuis n'importe quel navigateur, pratique sur une machine qui n'est pas la sienne.
- Inconvénients : un composant en plus à installer et à maintenir côté serveur (Websockify), des performances et des fonctions souvent plus limitées (transfert de fichiers, qualité d'image), et une connexion non chiffrée par défaut (il faut ajouter HTTPS ou un tunnel SSH).

---

## 6. Récapitulatif des commandes utilisées

| Étape | Commande |
|-------|----------|
| Mise à jour | `sudo apt update && sudo apt upgrade -y` |
| Installation de VNC | `sudo apt install tigervnc-standalone-server -y` |
| Installation de XFCE | `sudo apt install xfce4 xfce4-goodies -y` |
| Lancer VNC (écran 2) | `vncserver :2` ou `vncserver -localhost no :2` |
| Arrêter VNC | `vncserver -kill :2` |
| Lister les sessions | `vncserver -list` |
| Tunnel SSH | `ssh -p 2222 -L 5903:localhost:5902 khadyja@localhost` |
| Journaux SSH | `sudo journalctl -u ssh -n 20 --no-pager` |
| noVNC | `./utils/novnc_proxy --vnc localhost:5902` |

---

## 7. Problèmes rencontrés

### Problèmes résolus

| Problème | Ce qui a été observé | Solution |
|----------|----------------------|----------|
| Démarrage de la VM bloqué après la mise à jour | La VM restait sur le logo Ubuntu ou affichait un écran noir | La mise à jour avait installé un nouveau noyau (7.0.0-44). Démarrage avec l'ancien noyau 6.14.0-36 depuis le menu de démarrage (GRUB) |
| Écran `:1` indisponible | `A X11 server is already running for display :1` | Utilisation de l'écran `:2` (port 5902) après suppression des anciens fichiers de verrouillage |
| XFCE se fermait aussitôt | `startxfce4 cleanly exited too early` | Script `xstartup` réécrit avec `dbus-launch` |
| RealVNC : « Expiration du délai d'attente » | Le PC et la VM n'étaient plus sur le même réseau, l'adresse IP de la VM avait changé | Passage en NAT et redirection de ports VirtualBox (2222 et 5902) |
| RealVNC : « Fermeture inattendue de la connexion » | VNC n'écoutait que sur `127.0.0.1` à l'intérieur de la VM | Lancement avec `vncserver -localhost no :2` |

### Problème non résolu 1 : écran noir dans RealVNC

**Ce qui est observé :** la connexion à la session VNC fonctionne (le mot de passe est accepté et la fenêtre porte le nom `dyjub:2 (khadyja)`), mais seul un écran noir avec un curseur s'affiche. Le bureau XFCE n'apparaît pas.

**Cause probable :** le serveur VNC fonctionne, mais le bureau XFCE n'arrive pas à s'afficher dans la session. La VM utilise déjà un autre bureau (GNOME) pour l'utilisateur `khadyja`, et lancer XFCE en parallèle peut créer un conflit. Les avertissements de XFCE dans le journal (`xiccd`, `.Xresources` introuvable) vont dans ce sens, mais je n'ai pas pu confirmer la cause exacte.

**Pistes pour la suite :**

- vérifier si XFCE tourne dans la session avec `ps -u khadyja | grep -E "xfwm4|xfdesktop|xfce4-panel"`;
- tester d'abord une session très simple, comme le suggère TigerVNC lui-même : `vncserver -xstartup /usr/bin/xterm :2`;
- créer pour VNC un utilisateur dédié, qui n'ouvre pas de session GNOME en parallèle.

### Problème non résolu 2 : noVNC ne s'affiche pas dans le navigateur

**Ce qui est observé :** le proxy noVNC démarre correctement et écoute sur le port 6080, mais la page `vnc.html` ne s'affiche pas dans le navigateur du PC.

**Causes probables :**

- Le port **6080** n'est pas redirigé : seules les règles 2222 (SSH) et 5902 (VNC) ont été créées dans VirtualBox. Depuis le PC, `localhost:6080` ne mène donc nulle part. Il faut ajouter une règle (6080 → 6080) ou ouvrir un tunnel `ssh -p 2222 -L 6080:localhost:6080 khadyja@localhost`.
- Le proxy affiche l'adresse `http://dyjub:6080/vnc.html`, mais le nom `dyjub` n'est pas connu du PC Windows. Il faut utiliser `localhost` ou l'adresse IP.
- Même une fois la page affichée, l'écran restera noir tant que le problème 1 n'est pas réglé, car noVNC se connecte à la même session VNC.

---

## 8. Conclusion

J'ai installé et configuré un serveur VNC (TigerVNC avec XFCE) sur une machine Ubuntu, créé une session sur le port 5902, établi une connexion avec RealVNC Viewer depuis Windows et mis en place un tunnel SSH, vérifié dans les journaux. J'ai aussi installé noVNC et Websockify et lancé le proxy.

Deux points restent non résolus : le bureau XFCE reste noir dans la session VNC, et la page noVNC ne s'affiche pas dans le navigateur. Les causes probables et les pistes de correction sont décrites ci-dessus. Les principaux obstacles ont été d'ordre réseau (adresse IP de la VM qui change, mode de connexion de la VM, redirection de ports) et liés à l'environnement graphique de la VM.
