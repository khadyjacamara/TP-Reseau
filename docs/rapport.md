# TP final SMARTTECH : services réseau intégrés et partage SMB/Samba

**Auteure :** Khadyja Camara  
**Classe :** L3GLSI-C  
**Matière :** Services Réseaux Avancés (DGI/ESP-UCAD 2026-2027)  
**Date :** 15 décembre 2026  
**Environnement :** PC-WIN (Windows 11, VirtualBox), VM srv et VM cli-linux sous Ubuntu 24.04, domaine glsi.lan

## Objectif

Faire fonctionner ensemble DHCP (Kea), DNS (BIND9), SSH, RDP et noVNC autour d'un nouveau service de partage de fichiers SMB/Samba pour la PME SMARTTECH (domaine glsi.lan), automatiser les tâches répétitives et prouver par des tests que tout fonctionne.

## Architecture

![Schéma de l'architecture](images/00_schema.png)

## Plan d'adressage

| Machine / nom | Adresse | Rôle |
|---|---|---|
| pc-win.glsi.lan | 192.168.56.1 (hôte uniquement) | Portable Windows 11, partage Direction, clients SSH/RDP/noVNC |
| srv.glsi.lan | 192.168.56.10 (enp0s8) | Kea, BIND9, SSH, xrdp, noVNC, Samba (carte 1 en pont pour Internet) |
| cli-linux.glsi.lan | 192.168.56.50 (réservation Kea) | Client Linux, monte le partage Windows, lance les tests |
| fichiers.glsi.lan | alias (CNAME) de srv | Accès aux partages |
| bureau.glsi.lan | alias (CNAME) de srv | RDP (3389) et noVNC (6080) |
| Plage DHCP | 192.168.56.100 à 192.168.56.200 | Distribuée par Kea (domaine glsi.lan, DNS 192.168.56.10) |

## Ports et services

| Port | Service | Écoute |
|---|---|---|
| 22 | SSH (clé uniquement) | srv |
| 53 | DNS BIND9 | 192.168.56.10 et localhost |
| 67 | DHCP Kea | 192.168.56.10 (enp0s8) |
| 445 | SMB Samba | 192.168.56.10 et localhost |
| 3389 | RDP xrdp | 192.168.56.10 |
| 6080 | noVNC (websockify) | 192.168.56.10 |
| 5902 | Session VNC | 127.0.0.1 seulement (fermé depuis le réseau) |
| 139 | NetBIOS | fermé |

## Matrice des droits

Le fichier `spec/matrice-droits.yaml` décrit qui accède à quoi. Le script `appliquer-matrice.py` et les tests en sont tous deux générés.

```yaml
groupes:
  - glsi
  - direction

utilisateurs:
  - nom: bouki
    groupes: [glsi]
  - nom: toto
    groupes: [glsi]
  - nom: dg
    groupes: [glsi, direction]

partages:
  projets:
    chemin: /srv/samba/projets
    acces:
      glsi: ecriture
  direction:
    chemin: /srv/samba/direction
    chiffrement: obligatoire
    acces:
      direction: ecriture
  homes:
    chemin: /home/%U
    acces:
      proprietaire: ecriture
```

| Utilisateur (groupes) | projets | direction (chiffré) | Dossier personnel | Dossier des autres |
|---|---|---|---|---|
| bouki (glsi) | écriture | refusé | écriture | refusé |
| toto (glsi) | écriture | refusé | écriture | refusé |
| dg (glsi, direction) | écriture | écriture | écriture | refusé |

Partage Windows `Direction` (sur PC-WIN) : accès réservé au groupe `direction` (utilisateur `dg`), monté en permanence sur cli-linux.

## Sécurité

| Exigence | Mise en place | Figure |
|---|---|---|
| Kea jamais sur la carte en pont | interfaces : enp0s8 seulement | 8 |
| SMB3 minimum | server min protocol = SMB3 (clients en vers=3.1.1) | 39 |
| Signature obligatoire | server signing = mandatory | 39, 44 |
| Chiffrement exigé sur direction | smb encrypt = required | 39, 43 |
| Aucun accès invité | map to guest = never, guest ok = no | 42, 45 |
| Samba limité au réseau hôte uniquement | interfaces = lo 192.168.56.10/24, bind interfaces only | 39, 40 |
| SSH par clé uniquement | 01-cle-uniquement.conf | 17, 18 |
| RDP, noVNC et VNC limités | xrdp et websockify sur 192.168.56.10, VNC sur 127.0.0.1 | 19, 25 |
| SMBv1 désactivé sur Windows | Set-SmbServerConfiguration | 29 |
| Aucun mot de passe dans le dépôt | mots de passe générés dans /etc/smarttech (600), vérification | 41, 47, 48 |
| Identifiants de montage protégés | fichier /root/.smb-direction en 600 | 32, 34 |

## 1. Réseau et machines

Trois machines partagent un réseau hôte uniquement 192.168.56.0/24. Seule srv possède une seconde carte en pont pour accéder à Internet. Règle absolue du TP : Kea n'écoute jamais sur la carte en pont.

### Figure 1 : Réseau hôte uniquement de VirtualBox

```
VirtualBox > Fichier > Outils > Gestionnaire de réseau
```

![Figure 1](images/1_1.png)

**Interprétation :** La carte hôte uniquement de Windows est configurée en 192.168.56.1/255.255.255.0. Le serveur DHCP intégré de VirtualBox est désactivé pour ne pas entrer en conflit avec Kea.

### Figure 2 : Adresses de Windows

```
ipconfig
```

![Figure 2](images/2_1.png)

**Interprétation :** La carte « Ethernet 2 » porte 192.168.56.1 (réseau hôte uniquement). La carte vEthernet (Default Switch) appartient à Hyper-V et n'est pas utilisée dans ce TP.

### Figure 3 : Cartes réseau de la VM srv

```
VirtualBox > srv > Configuration > Réseau > Adapter 1 et Adapter 2
```

![Figure 3](images/3-4_1.png)

![Figure 3](images/3-4_2.png)

**Interprétation :** Adapter 1 : accès par pont (Wi-Fi), pour Internet. Adapter 2 : réseau privé hôte, pour le réseau du TP.

### Figure 4 : Adresses de srv avant configuration

```
ip -br a
```

![Figure 4](images/5_1.png)

**Interprétation :** enp0s8 portait encore l'ancienne adresse 192.168.100.1 des TP précédents. enp0s3 (pont) a reçu une adresse de la box.

### Figure 5 : Adresse fixe 192.168.56.10

```
sudo nmcli con mod lan-dhcp connection.id lan-hostonly ipv4.method manual ipv4.addresses 192.168.56.10/24
sudo nmcli con up lan-hostonly
ip -br a
ping -c 3 192.168.56.1
```

![Figure 5](images/6_1.png)

**Interprétation :** enp0s8 porte maintenant 192.168.56.10/24 et srv joint Windows (192.168.56.1).

### Figure 6 : Nom de la machine

```
sudo hostnamectl set-hostname srv
cat /etc/hosts
hostnamectl
```

![Figure 6](images/7_1.png)

![Figure 6](images/7_2.png)

**Interprétation :** La VM s'appelle srv (la ligne 127.0.1.1 srv du fichier /etc/hosts le confirme).

### Figure 7 : Carte de cli-linux

```
VirtualBox > client1 > Configuration > Réseau > Adapter 1
```

![Figure 7](images/9_1.png)

**Interprétation :** cli-linux (ancienne VM client1) est uniquement sur le réseau privé hôte. Son adresse MAC (08:00:27:AA:95:86) sert à la réservation Kea.

## 2. DHCP avec Kea

Kea distribue les adresses du réseau hôte uniquement. Il n'écoute que sur enp0s8. Les baux sont stockés dans un fichier (memfile) : aucun mot de passe de base de données n'est donc nécessaire dans le dépôt. Réservation : 192.168.56.50 pour cli-linux, DNS 192.168.56.10, domaine glsi.lan.

### Figure 8 : Configuration de Kea et écoute

```
sudo kea-dhcp4 -t /etc/kea/kea-dhcp4.conf
sudo systemctl restart kea-dhcp4-server
systemctl is-active kea-dhcp4-server
sudo ss -lunp | grep -E ':67\b'
```

![Figure 8](images/10-11_1.png)

![Figure 8](images/10-11_2.png)

**Interprétation :** Le test de configuration valide le sous-réseau 192.168.56.0/24 et l'écoute sur enp0s8 uniquement. Le port 67 n'est ouvert que sur 192.168.56.10 : Kea n'écoute jamais sur la carte en pont.

### Figure 9 : cli-linux reçoit sa réservation

```
ip -br a
resolvectl status enp0s3
```

![Figure 9](images/12_1.png)

**Interprétation :** cli-linux obtient 192.168.56.50/24 par DHCP. Le DNS et le domaine distribués sont vérifiés par les tests automatisés (Figure du rapport de tests).

## 3. DNS avec BIND9

Zones directe glsi.lan et inverse 56.168.192.in-addr.arpa. Enregistrements pour srv, pc-win et cli-linux (directs et inverses), alias fichiers et bureau vers srv. La récursivité est limitée au réseau 192.168.56.0/24.

### Figure 10 : Vérification de la configuration et des zones

```
sudo named-checkconf
sudo named-checkzone glsi.lan /etc/bind/zones/db.glsi.lan
sudo named-checkzone 56.168.192.in-addr.arpa /etc/bind/zones/db.56.inv
cat /etc/bind/named.conf.options /etc/bind/zones/db.glsi.lan /etc/bind/zones/db.56.inv
```

![Figure 10](images/13-14_1.png)

![Figure 10](images/13-14_2.png)

![Figure 10](images/13-14_3.png)

**Interprétation :** Les deux zones se chargent avec le numéro de série 2026121401. Les noms complets se terminent par un point. listen-on et allow-recursion sont limités à localhost et au réseau hôte uniquement.

### Figure 11 : BIND actif sur 192.168.56.10

```
sudo systemctl restart named
systemctl is-active named
sudo ss -tulnp | grep 192.168.56.10
```

![Figure 11](images/15_1.png)

**Interprétation :** named écoute en UDP et en TCP sur 192.168.56.10:53.

### Figure 12 : Résolutions directes et inverse

```
dig @192.168.56.10 srv.glsi.lan +short
dig @192.168.56.10 pc-win.glsi.lan +short
dig @192.168.56.10 cli-linux.glsi.lan +short
dig @192.168.56.10 fichiers.glsi.lan
dig @192.168.56.10 bureau.glsi.lan +short
dig @192.168.56.10 -x 192.168.56.50 +short
```

![Figure 12](images/16_1.png)

![Figure 12](images/16_2.png)

**Interprétation :** Les alias fichiers et bureau renvoient le CNAME vers srv.glsi.lan puis son adresse 192.168.56.10. La résolution inverse de 192.168.56.50 donne cli-linux.glsi.lan.

## 4. Résolution des noms glsi.lan sur Windows

Une règle NRPT ciblée envoie à srv uniquement les requêtes du domaine .glsi.lan. Le DNS de la box reste utilisé pour tout le reste.

### Figure 13 : Règle NRPT

```
Add-DnsClientNrptRule -Namespace ".glsi.lan" -NameServers "192.168.56.10"
Get-DnsClientNrptRule
```

![Figure 13](images/17_1.png)

**Interprétation :** La règle porte sur l'espace de noms .glsi.lan avec le serveur 192.168.56.10.

### Figure 14 : Résolution depuis Windows

```
Clear-DnsClientCache
Resolve-DnsName srv.glsi.lan
Resolve-DnsName fichiers.glsi.lan
Resolve-DnsName bureau.glsi.lan
```

![Figure 14](images/18_1.png)

![Figure 14](images/18_2.png)

**Interprétation :** Windows résout les trois noms par srv. fichiers et bureau sont des CNAME vers srv.glsi.lan (192.168.56.10).

## 5. SSH par clé uniquement

Connexion par clé depuis Windows et depuis cli-linux. L'authentification par mot de passe est désactivée sur srv (fichier /etc/ssh/sshd_config.d/01-cle-uniquement.conf).

### Figure 15 : Connexion par clé depuis Windows

```
ssh khadyja@srv.glsi.lan
```

![Figure 15](images/20_1.png)

**Interprétation :** Première connexion par le nom DNS : la clé d'hôte est acceptée puis l'ouverture de session se fait sans mot de passe.

### Figure 16 : Clé de cli-linux

```
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519
ssh-copy-id khadyja@srv.glsi.lan
ssh khadyja@srv.glsi.lan hostname
```

![Figure 16](images/21_1.png)

**Interprétation :** Une clé existait déjà (aucun écrasement). Elle est copiée sur srv puis la commande distante renvoie srv sans demander de mot de passe.

### Figure 17 : Durcissement de sshd

```
sudo grep -rn "PasswordAuthentication" /etc/ssh/sshd_config /etc/ssh/sshd_config.d/
sudo sshd -t
sudo systemctl reload ssh
```

![Figure 17](images/22_1.png)

**Interprétation :** Le fichier 01-cle-uniquement.conf (PasswordAuthentication no, PubkeyAuthentication yes, PermitRootLogin no) passe avant les autres réglages. sshd -t ne signale aucune erreur.

### Figure 18 : Mot de passe refusé, clé acceptée

```
ssh -o PubkeyAuthentication=no khadyja@srv.glsi.lan
ssh khadyja@srv.glsi.lan hostname
```

![Figure 18](images/23_1.png)

**Interprétation :** Sans clé, la connexion est refusée (Permission denied (publickey)). Avec la clé, la commande renvoie srv.

## 6. RDP et noVNC sur bureau.glsi.lan

Un utilisateur dédié (distant) ouvre une session XFCE. xrdp (RDP) et noVNC (navigateur) écoutent uniquement sur 192.168.56.10. La session VNC (écran :2, port 5902) n'écoute que sur 127.0.0.1 : noVNC est son unique porte d'entrée. Les deux services démarrent automatiquement (systemd).

### Figure 19 : xrdp limité au réseau hôte uniquement

```
echo "startxfce4" | sudo tee /home/distant/.xsession
sudo adduser xrdp ssl-cert
grep -n '^port=' /etc/xrdp/xrdp.ini
sudo ss -tlnp | grep 3389
```

![Figure 19](images/24_1.png)

![Figure 19](images/24_2.png)

![Figure 19](images/24_3.png)

**Interprétation :** Une seule ligne port=tcp://192.168.56.10:3389 (les autres modules restent en port=-1). xrdp écoute seulement sur 192.168.56.10:3389.

### Figure 20 : Port 3389 joignable par le nom bureau.glsi.lan

```
Test-NetConnection bureau.glsi.lan -Port 3389
```

![Figure 20](images/25_1.png)

**Interprétation :** bureau.glsi.lan se résout en 192.168.56.10 et le port répond (TcpTestSucceeded : True).

### Figure 21 : Client Bureau à distance

```
mstsc  (Ordinateur : bureau.glsi.lan, utilisateur : distant)
```

![Figure 21](images/26_1.png)

**Interprétation :** La connexion se fait par le nom DNS de l'alias bureau.

### Figure 22 : Avertissement de certificat

```
(fenêtre Windows à la première connexion)
```

![Figure 22](images/27_1.png)

**Interprétation :** Le certificat de xrdp est auto-signé et son nom (srv) diffère de l'alias demandé (bureau) : l'avertissement est normal dans ce TP.

### Figure 23 : Bureau XFCE par RDP

```
(session ouverte dans mstsc)
```

![Figure 23](images/28_1.png)

**Interprétation :** Le bureau de l'utilisateur distant s'affiche dans la fenêtre RDP.

### Figure 24 : Session VNC de l'utilisateur distant

```
sudo -u distant -H vncserver -localhost yes :2
```

![Figure 24](images/29_1.png)

**Interprétation :** L'écran :1 étant déjà pris par la session de la VM, la session VNC utilise l'écran :2 (port 5902), limitée à localhost.

### Figure 25 : noVNC : lancement, écoute et services permanents

```
websockify --web /usr/share/novnc 192.168.56.10:6080 localhost:5902
sudo ss -tlnp | grep 6080
systemctl is-active vnc-distant novnc
sudo ss -tlnp | grep -E ':(5902|6080)\b'
```

![Figure 25](images/30-31_1.png)

![Figure 25](images/30-31_2.png)

![Figure 25](images/30-31_3.png)

**Interprétation :** websockify n'écoute que sur 192.168.56.10:6080. Une fois testé à la main, il est transformé en service (novnc.service, avec vnc-distant.service) : les deux sont actifs, 5902 reste sur 127.0.0.1.

### Figure 26 : noVNC dans le navigateur

```
http://bureau.glsi.lan:6080/vnc.html
```

![Figure 26](images/32_1.png)

**Interprétation :** Le même bureau s'affiche dans le navigateur, par le nom bureau.glsi.lan.

### Figure 27 : Services après redémarrage de l'infrastructure

```
systemctl is-active kea-dhcp4-server named ssh xrdp vnc-distant novnc
sudo ss -tulnp | grep -E ':(22|53|67|3389|5902|6080)\b'
```

![Figure 27](images/33_1.png)

**Interprétation :** Les six services sont actifs et démarrent seuls. Aucun port de service n'est ouvert sur 0.0.0.0.

## 7. Partage Windows « Direction » monté sur cli-linux

Groupe direction et utilisateur dg sur Windows, dossier C:\Partages\Direction avec droits NTFS (administrateurs, SYSTEM, groupe direction) et droits de partage pour le groupe direction. SMBv1 est désactivé. cli-linux monte le partage de façon permanente par le nom pc-win.glsi.lan, avec des identifiants stockés dans un fichier protégé (droits 600), hors dépôt.

### Figure 28 : Groupe, utilisateur et droits NTFS

```
icacls C:\Partages\Direction
Get-LocalGroupMember -Group "direction"
Get-LocalUser -Name "dg"
```

![Figure 28](images/34-35_1.png)

![Figure 28](images/34-35_2.png)

**Interprétation :** Seuls direction (modification), SYSTEM et Administrateurs ont accès. dg est membre de direction.

### Figure 29 : SMBv1 désactivé et partage

```
Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force
Get-SmbServerConfiguration | Select EnableSMB1Protocol, EnableSMB2Protocol, RequireSecuritySignature
New-SmbShare -Name "Direction" -Path "C:\Partages\Direction" -FullAccess "direction"
Get-SmbShare / Get-SmbShareAccess
```

![Figure 29](images/36_1.png)

**Interprétation :** SMBv1 est désactivé. Le partage Direction pointe sur le dossier et n'est accessible qu'au groupe direction.

### Figure 30 : Pare-feu et profil réseau

```
New-NetFirewallRule -DisplayName "SMB Direction (reseau hote uniquement)" -Direction Inbound -Protocol TCP -LocalPort 445 -RemoteAddress 192.168.56.0/24 -Action Allow
Get-NetConnectionProfile | Select InterfaceAlias, NetworkCategory
```

![Figure 30](images/37_1.png)

**Interprétation :** Le port 445 n'est ouvert que pour 192.168.56.0/24 : le Wi-Fi de la box n'a pas accès au partage.

### Figure 31 : Installation de cifs-utils

```
sudo apt install cifs-utils -y
```

![Figure 31](images/38_1.png)

**Interprétation :** cli-linux n'a pas d'Internet : une carte NAT a été activée temporairement pour installer le paquet, puis retirée.

### Figure 32 : Montage depuis cli-linux

```
getent hosts pc-win.glsi.lan
nc -zv pc-win.glsi.lan 445
sudo chmod 600 /root/.smb-direction
sudo ls -l /root/.smb-direction
sudo mount -t cifs //pc-win.glsi.lan/Direction /mnt/direction -o credentials=/root/.smb-direction,vers=3.0,uid=khadyja,gid=khadyja
touch /mnt/direction/test-cli-linux.txt && ls -l /mnt/direction
```

![Figure 32](images/39_1.png)

**Interprétation :** pc-win.glsi.lan se résout en 192.168.56.1, le port 445 répond, le fichier d'identifiants est en -rw------- (root) et l'écriture dans le partage fonctionne.

### Figure 33 : Fichier arrivé sur Windows

```
dir C:\Partages\Direction
```

![Figure 33](images/40_1.png)

**Interprétation :** Le fichier créé depuis cli-linux est présent dans le dossier Windows.

### Figure 34 : Montage permanent (/etc/fstab)

```
tail -n 2 /etc/fstab
```

![Figure 34](images/41_1.png)

**Interprétation :** La ligne fstab ne contient aucun mot de passe : seulement le chemin du fichier d'identifiants. Les options nofail et x-systemd.automount évitent de bloquer le démarrage si Windows est éteint.

## 8. Samba sur srv

Partages projets, direction et homes selon la matrice des droits. Configuration de sécurité : SMB3 minimum, signature obligatoire, chiffrement exigé sur direction, aucun accès invité, écoute limitée au réseau hôte uniquement, NetBIOS désactivé.

### Figure 35 : Installation et services Samba

```
sudo apt install samba -y
sudo systemctl disable --now nmbd
sudo systemctl stop smbd
sudo systemctl disable --now samba-ad-dc
sudo systemctl mask samba-ad-dc
systemctl is-enabled samba-ad-dc smbd nmbd
```

![Figure 35](images/42_1.png)

![Figure 35](images/42_2.png)

**Interprétation :** L'installation avait activé le contrôleur de domaine samba-ad-dc, inutile ici : il est désactivé et masqué. nmbd est désactivé, smbd est activé après écriture de la configuration.

### Figure 36 : Script d'application de la matrice : première exécution

```
chmod +x ~/smarttech/scripts/appliquer-matrice.py
sudo ~/smarttech/scripts/appliquer-matrice.py
```

![Figure 36](images/44_1.png)

**Interprétation :** Groupes, utilisateurs, comptes Samba et dossiers sont créés ([+]).

### Figure 37 : Deuxième exécution : aucun doublon

```
sudo ~/smarttech/scripts/appliquer-matrice.py
```

![Figure 37](images/45_1.png)

**Interprétation :** Le script se relance sans erreur : tout est signalé « déjà présent » ([=]).

### Figure 38 : Vérification des groupes, comptes et dossiers

```
getent group glsi direction
sudo pdbedit -L
ls -ld /srv/samba/projets /srv/samba/direction
```

![Figure 38](images/46_1.png)

**Interprétation :** dg est dans glsi et direction, bouki et toto seulement dans glsi. Les trois comptes existent dans Samba. Les dossiers sont en drwxrws--- (setgid, groupe propriétaire glsi ou direction).

### Figure 39 : Configuration Samba (testparm)

```
testparm -s
```

![Figure 39](images/47_1.png)

![Figure 39](images/47_2.png)

**Interprétation :** Configuration valide : SMB3 minimum, signature obligatoire, interfaces limitées, et smb encrypt = required dans la section [direction].

### Figure 40 : Écoute et pare-feu

```
sudo systemctl enable --now smbd
systemctl is-active smbd
sudo ss -tlnp | grep -E ':(139|445)\b'
sudo ufw status
```

![Figure 40](images/48_1.png)

**Interprétation :** smbd écoute sur 127.0.0.1:445 et 192.168.56.10:445 (le [::1] est la boucle locale IPv6), pas sur 0.0.0.0, et rien sur le port 139.

### Figure 41 : Mots de passe générés hors dépôt

```
sudo ls -l /etc/smarttech/mots-de-passe
```

![Figure 41](images/49_1.png)

**Interprétation :** Les mots de passe des comptes de test sont générés aléatoirement et rangés dans un fichier en 600 appartenant à root, hors du dépôt Git.

### Figure 42 : Tests d'accès manuels

```
sudo mount -t cifs //srv.glsi.lan/projets /mnt/test -o username=bouki,password="$(pw bouki)",vers=3.1.1,...
... //srv.glsi.lan/direction ... username=bouki ...,seal
... //srv.glsi.lan/direction ... username=dg ...,seal
... //srv.glsi.lan/projets ... guest
```

![Figure 42](images/50_1.png)

**Interprétation :** bouki écrit dans projets mais est refusé sur direction (erreur 13). dg écrit dans direction en chiffré. L'accès invité est refusé.

### Figure 43 : Preuve du chiffrement avec tcpdump

```
sudo timeout 60 tcpdump -i enp0s8 -n -s0 -w /tmp/avant.pcap port 445   (écriture dans projets)
sudo grep -a -c "SECRET-SMARTTECH" /tmp/avant.pcap
sudo timeout 60 tcpdump -i enp0s8 -n -s0 -w /tmp/apres.pcap port 445   (écriture dans direction)
sudo grep -a -c "SECRET-SMARTTECH" /tmp/apres.pcap
```

![Figure 43](images/51-52_1.png)

![Figure 43](images/51-52_2.png)

**Interprétation :** Avant (partage projets, sans chiffrement) : le texte confidentiel est retrouvé dans la capture réseau (1). Après (partage direction, chiffrement exigé) : le texte n'apparaît pas (0). Les fichiers pcap sont supprimés ensuite.

### Figure 44 : Signature et chiffrement dans smbstatus

```
ssh khadyja@srv.glsi.lan sudo -n /usr/bin/smbstatus -S
```

![Figure 44](images/53_1.png)

**Interprétation :** Sur le partage projets, la colonne Encryption vaut « - » et la colonne Signing AES-128-CMAC : la signature est active, le chiffrement non. Le test automatisé ne regarde que la colonne Encryption.

## 9. Automatisation, tests et dépôt Git

Le script appliquer-matrice.py lit spec/matrice-droits.yaml. Le script lancer-tests.py, exécuté depuis cli-linux avec la commande tests-smarttech, génère ses tests de droits à partir du même fichier YAML.

### Figure 45 : Tests automatisés : 41 sur 41

```
tests-smarttech | tee ~/rapport-tests.txt
grep -c ECHEC ~/rapport-tests.txt; tail -n 1 ~/rapport-tests.txt
```

![Figure 45](images/54-55_1.png)

![Figure 45](images/54-55_2.png)

![Figure 45](images/54-55_3.png)

**Interprétation :** DHCP (3), DNS (8), SSH (2), ports (8), droits (15), accès invité (3) et chiffrement (2) : 41 tests réussis, aucun échec.

### Figure 46 : Script PowerShell de configuration de Windows

```
powershell -ExecutionPolicy Bypass -File .\configurer-windows.ps1
```

![Figure 46](images/56_1.png)

**Interprétation :** Le script est relançable : tout est déjà présent ([=]). Aucun mot de passe n'est écrit dans le fichier (il est demandé à la saisie, seulement si dg n'existe pas).

### Figure 47 : Aucun mot de passe dans le dépôt

```
sudo awk -F: '{print $2}' /etc/smarttech/mots-de-passe | while IFS= read -r p; do grep -rIlF -- "$p" ~/smarttech/ && echo ALERTE; done; echo Verification terminee
```

![Figure 47](images/57_1.png)

**Interprétation :** Aucun mot de passe généré ne figure dans les fichiers du dépôt (la commande ne compare que, sans jamais les afficher).

### Figure 48 : Fichiers versionnés

```
git ls-files
```

![Figure 48](images/58_1.png)

**Interprétation :** kea-dhcp4.conf, les zones DNS, smb.conf, sshd_config, la matrice, les scripts et les tests sont versionnés.

### Figure 49 : Démonstration : ajout d'un utilisateur

```
git -C ~/smarttech diff
sudo ~/smarttech/scripts/appliquer-matrice.py
```

![Figure 49](images/59-60_1.png)

![Figure 49](images/59-60_2.png)

**Interprétation :** Ajout de fatou (groupe glsi) dans la matrice, puis relance du script : seuls l'utilisateur et le compte Samba de fatou sont créés ([+]).

### Figure 50 : Tests après ajout : 50 sur 50

```
tests-smarttech
```

![Figure 50](images/61_1.png)

**Interprétation :** Les tests de fatou sont apparus sans modifier le script de tests : 50 tests réussis. L'utilisateur de démonstration a ensuite été supprimé et la matrice d'origine rétablie.

## 10. Difficultés rencontrées

Quelques problèmes rencontrés pendant le TP, avec leur cause et leur correction. L'un d'eux est illustré ci-dessous.

### Figure 51 : Erreur « Error connecting to user session » (xrdp)

```
sudo systemctl restart xrdp-sesman xrdp
```

![Figure 51](images/D1_1.png)

**Interprétation :** Cause : une commande sed avait remplacé toutes les lignes port= de xrdp.ini, y compris celle du module Xorg. Correction : port=-1 partout, puis l'adresse 192.168.56.10 seulement sur la première ligne.

## Rapport de tests

Les 41 tests sont lancés par une seule commande depuis cli-linux (`tests-smarttech`). Le détail est dans [`rapport-tests.txt`](rapport-tests.txt) et sur les figures 45.

| Catégorie | Tests | Résultat |
|---|---|---|
| DHCP (adresse, DNS et domaine reçus) | 3 | OK |
| DNS (5 directs, 3 inverses) | 8 | OK |
| SSH (clé acceptée, mot de passe refusé) | 2 | OK |
| Ports (6 ouverts, 2 fermés sur srv ; 445 sur pc-win) | 8 | OK |
| Droits (générés depuis le YAML) | 15 | OK |
| Accès invité refusé | 3 | OK |
| Chiffrement (projets non chiffré, direction chiffré) | 2 | OK |
| Total | 41 | 41/41 réussis |

Après l'ajout d'un utilisateur dans la matrice, le nombre de tests augmente tout seul (50 sur 50 sur la figure 50).

## Difficultés rencontrées

| Problème | Cause | Solution |
|---|---|---|
| xrdp : « Error connecting to user session » | sed avait modifié toutes les lignes port= | port=-1 partout puis adresse sur la 1re ligne |
| RDP : écran noir | session XFCE sans bus de session | paquet dbus-x11 et .xsession avec dbus-launch |
| VNC : écran :1 déjà pris | session de la VM sur :1 | session de distant sur :2 (port 5902) |
| noVNC : Authentication failure | mot de passe VNC distinct du compte (8 caractères) | vncpasswd puis redémarrage de la session |
| mount : erreur 95 en vers=3.0 | Samba négocie SMB 3.1.1 | vers=3.1.1 pour les montages vers srv |
| Écriture refusée après montage | partage attribué à root | options uid=khadyja,gid=khadyja |
| Test « projets non chiffré » en échec | la colonne Signing contient AES | test limité à la colonne Encryption |
| apt impossible sur cli-linux | pas d'accès Internet | carte NAT temporaire |
| samba-ad-dc activé par l'installation | service inutile | désactivé et masqué |
