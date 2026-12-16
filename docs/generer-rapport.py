#!/usr/bin/env python3
"""Genere rapport.md et rapport.pdf a partir des captures du dossier images/.
Usage : python3 generer-rapport.py   (necessite python3-reportlab et python3-pil)
Pour remplacer une capture : ecraser le fichier images/<cle>_<n>.png puis relancer."""
import os
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image as RLImage, KeepTogether, PageBreak,
                                Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE, "images")

TITRE = "TP final SMARTTECH : services réseau intégrés et partage SMB/Samba"
AUTEURE = "Khadyja Camara"
CLASSE = "L3GLSI-C"
MATIERE = "Services Réseaux Avancés (DGI/ESP-UCAD 2026-2027)"
DATE = "15 décembre 2026"
ENVIRONNEMENT = ("PC-WIN (Windows 11, VirtualBox), VM srv et VM cli-linux sous Ubuntu 24.04, "
                 "domaine glsi.lan")

# ----------------------------------------------------------------------------
# Contenu : (cle, titre, [commandes], interpretation, nombre d'images)
# ----------------------------------------------------------------------------
SECTIONS = [
 ("1. Réseau et machines",
  "Trois machines partagent un réseau hôte uniquement 192.168.56.0/24. Seule srv possède une "
  "seconde carte en pont pour accéder à Internet. Règle absolue du TP : Kea n'écoute jamais sur "
  "la carte en pont.",
  [
   ("1", "Réseau hôte uniquement de VirtualBox", ["VirtualBox > Fichier > Outils > Gestionnaire de réseau"],
    "La carte hôte uniquement de Windows est configurée en 192.168.56.1/255.255.255.0. Le serveur DHCP "
    "intégré de VirtualBox est désactivé pour ne pas entrer en conflit avec Kea.", 1),
   ("2", "Adresses de Windows", ["ipconfig"],
    "La carte « Ethernet 2 » porte 192.168.56.1 (réseau hôte uniquement). La carte vEthernet (Default Switch) "
    "appartient à Hyper-V et n'est pas utilisée dans ce TP.", 1),
   ("3-4", "Cartes réseau de la VM srv", ["VirtualBox > srv > Configuration > Réseau > Adapter 1 et Adapter 2"],
    "Adapter 1 : accès par pont (Wi-Fi), pour Internet. Adapter 2 : réseau privé hôte, pour le réseau du TP.", 2),
   ("5", "Adresses de srv avant configuration", ["ip -br a"],
    "enp0s8 portait encore l'ancienne adresse 192.168.100.1 des TP précédents. enp0s3 (pont) a reçu une "
    "adresse de la box.", 1),
   ("6", "Adresse fixe 192.168.56.10", [
      "sudo nmcli con mod lan-dhcp connection.id lan-hostonly ipv4.method manual ipv4.addresses 192.168.56.10/24",
      "sudo nmcli con up lan-hostonly", "ip -br a", "ping -c 3 192.168.56.1"],
    "enp0s8 porte maintenant 192.168.56.10/24 et srv joint Windows (192.168.56.1).", 1),
   ("7", "Nom de la machine", ["sudo hostnamectl set-hostname srv", "cat /etc/hosts", "hostnamectl"],
    "La VM s'appelle srv (la ligne 127.0.1.1 srv du fichier /etc/hosts le confirme).", 2),
   ("9", "Carte de cli-linux", ["VirtualBox > client1 > Configuration > Réseau > Adapter 1"],
    "cli-linux (ancienne VM client1) est uniquement sur le réseau privé hôte. Son adresse MAC "
    "(08:00:27:AA:95:86) sert à la réservation Kea.", 1),
  ]),
 ("2. DHCP avec Kea",
  "Kea distribue les adresses du réseau hôte uniquement. Il n'écoute que sur enp0s8. Les baux sont "
  "stockés dans un fichier (memfile) : aucun mot de passe de base de données n'est donc nécessaire dans "
  "le dépôt. Réservation : 192.168.56.50 pour cli-linux, DNS 192.168.56.10, domaine glsi.lan.",
  [
   ("10-11", "Configuration de Kea et écoute", [
      "sudo kea-dhcp4 -t /etc/kea/kea-dhcp4.conf", "sudo systemctl restart kea-dhcp4-server",
      "systemctl is-active kea-dhcp4-server", "sudo ss -lunp | grep -E ':67\\b'"],
    "Le test de configuration valide le sous-réseau 192.168.56.0/24 et l'écoute sur enp0s8 uniquement. "
    "Le port 67 n'est ouvert que sur 192.168.56.10 : Kea n'écoute jamais sur la carte en pont.", 2),
   ("12", "cli-linux reçoit sa réservation", ["ip -br a", "resolvectl status enp0s3"],
    "cli-linux obtient 192.168.56.50/24 par DHCP. Le DNS et le domaine distribués sont vérifiés par "
    "les tests automatisés (Figure du rapport de tests).", 1),
  ]),
 ("3. DNS avec BIND9",
  "Zones directe glsi.lan et inverse 56.168.192.in-addr.arpa. Enregistrements pour srv, pc-win et "
  "cli-linux (directs et inverses), alias fichiers et bureau vers srv. La récursivité est limitée au "
  "réseau 192.168.56.0/24.",
  [
   ("13-14", "Vérification de la configuration et des zones", [
      "sudo named-checkconf", "sudo named-checkzone glsi.lan /etc/bind/zones/db.glsi.lan",
      "sudo named-checkzone 56.168.192.in-addr.arpa /etc/bind/zones/db.56.inv",
      "cat /etc/bind/named.conf.options /etc/bind/zones/db.glsi.lan /etc/bind/zones/db.56.inv"],
    "Les deux zones se chargent avec le numéro de série 2026121401. Les noms complets se terminent par "
    "un point. listen-on et allow-recursion sont limités à localhost et au réseau hôte uniquement.", 3),
   ("15", "BIND actif sur 192.168.56.10", ["sudo systemctl restart named", "systemctl is-active named",
                                           "sudo ss -tulnp | grep 192.168.56.10"],
    "named écoute en UDP et en TCP sur 192.168.56.10:53.", 1),
   ("16", "Résolutions directes et inverse", [
      "dig @192.168.56.10 srv.glsi.lan +short", "dig @192.168.56.10 pc-win.glsi.lan +short",
      "dig @192.168.56.10 cli-linux.glsi.lan +short", "dig @192.168.56.10 fichiers.glsi.lan",
      "dig @192.168.56.10 bureau.glsi.lan +short", "dig @192.168.56.10 -x 192.168.56.50 +short"],
    "Les alias fichiers et bureau renvoient le CNAME vers srv.glsi.lan puis son adresse 192.168.56.10. "
    "La résolution inverse de 192.168.56.50 donne cli-linux.glsi.lan.", 2),
  ]),
 ("4. Résolution des noms glsi.lan sur Windows",
  "Une règle NRPT ciblée envoie à srv uniquement les requêtes du domaine .glsi.lan. Le DNS de la box "
  "reste utilisé pour tout le reste.",
  [
   ("17", "Règle NRPT", ['Add-DnsClientNrptRule -Namespace ".glsi.lan" -NameServers "192.168.56.10"',
                         "Get-DnsClientNrptRule"],
    "La règle porte sur l'espace de noms .glsi.lan avec le serveur 192.168.56.10.", 1),
   ("18", "Résolution depuis Windows", ["Clear-DnsClientCache", "Resolve-DnsName srv.glsi.lan",
                                        "Resolve-DnsName fichiers.glsi.lan", "Resolve-DnsName bureau.glsi.lan"],
    "Windows résout les trois noms par srv. fichiers et bureau sont des CNAME vers srv.glsi.lan "
    "(192.168.56.10).", 2),
  ]),
 ("5. SSH par clé uniquement",
  "Connexion par clé depuis Windows et depuis cli-linux. L'authentification par mot de passe est "
  "désactivée sur srv (fichier /etc/ssh/sshd_config.d/01-cle-uniquement.conf).",
  [
   ("20", "Connexion par clé depuis Windows", ["ssh khadyja@srv.glsi.lan"],
    "Première connexion par le nom DNS : la clé d'hôte est acceptée puis l'ouverture de session se fait "
    "sans mot de passe.", 1),
   ("21", "Clé de cli-linux", ["ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519", "ssh-copy-id khadyja@srv.glsi.lan",
                               "ssh khadyja@srv.glsi.lan hostname"],
    "Une clé existait déjà (aucun écrasement). Elle est copiée sur srv puis la commande distante "
    "renvoie srv sans demander de mot de passe.", 1),
   ("22", "Durcissement de sshd", [
      'sudo grep -rn "PasswordAuthentication" /etc/ssh/sshd_config /etc/ssh/sshd_config.d/', "sudo sshd -t",
      "sudo systemctl reload ssh"],
    "Le fichier 01-cle-uniquement.conf (PasswordAuthentication no, PubkeyAuthentication yes, "
    "PermitRootLogin no) passe avant les autres réglages. sshd -t ne signale aucune erreur.", 1),
   ("23", "Mot de passe refusé, clé acceptée", [
      "ssh -o PubkeyAuthentication=no khadyja@srv.glsi.lan", "ssh khadyja@srv.glsi.lan hostname"],
    "Sans clé, la connexion est refusée (Permission denied (publickey)). Avec la clé, la commande "
    "renvoie srv.", 1),
  ]),
 ("6. RDP et noVNC sur bureau.glsi.lan",
  "Un utilisateur dédié (distant) ouvre une session XFCE. xrdp (RDP) et noVNC (navigateur) écoutent "
  "uniquement sur 192.168.56.10. La session VNC (écran :2, port 5902) n'écoute que sur 127.0.0.1 : "
  "noVNC est son unique porte d'entrée. Les deux services démarrent automatiquement (systemd).",
  [
   ("24", "xrdp limité au réseau hôte uniquement", [
      'echo "startxfce4" | sudo tee /home/distant/.xsession', "sudo adduser xrdp ssl-cert",
      "grep -n '^port=' /etc/xrdp/xrdp.ini", "sudo ss -tlnp | grep 3389"],
    "Une seule ligne port=tcp://192.168.56.10:3389 (les autres modules restent en port=-1). xrdp écoute "
    "seulement sur 192.168.56.10:3389.", 3),
   ("25", "Port 3389 joignable par le nom bureau.glsi.lan", ["Test-NetConnection bureau.glsi.lan -Port 3389"],
    "bureau.glsi.lan se résout en 192.168.56.10 et le port répond (TcpTestSucceeded : True).", 1),
   ("26", "Client Bureau à distance", ["mstsc  (Ordinateur : bureau.glsi.lan, utilisateur : distant)"],
    "La connexion se fait par le nom DNS de l'alias bureau.", 1),
   ("27", "Avertissement de certificat", ["(fenêtre Windows à la première connexion)"],
    "Le certificat de xrdp est auto-signé et son nom (srv) diffère de l'alias demandé (bureau) : "
    "l'avertissement est normal dans ce TP.", 1),
   ("28", "Bureau XFCE par RDP", ["(session ouverte dans mstsc)"],
    "Le bureau de l'utilisateur distant s'affiche dans la fenêtre RDP.", 1),
   ("29", "Session VNC de l'utilisateur distant", ["sudo -u distant -H vncserver -localhost yes :2"],
    "L'écran :1 étant déjà pris par la session de la VM, la session VNC utilise l'écran :2 (port 5902), "
    "limitée à localhost.", 1),
   ("30-31", "noVNC : lancement, écoute et services permanents", [
      "websockify --web /usr/share/novnc 192.168.56.10:6080 localhost:5902", "sudo ss -tlnp | grep 6080",
      "systemctl is-active vnc-distant novnc", "sudo ss -tlnp | grep -E ':(5902|6080)\\b'"],
    "websockify n'écoute que sur 192.168.56.10:6080. Une fois testé à la main, il est transformé en "
    "service (novnc.service, avec vnc-distant.service) : les deux sont actifs, 5902 reste sur 127.0.0.1.", 3),
   ("32", "noVNC dans le navigateur", ["http://bureau.glsi.lan:6080/vnc.html"],
    "Le même bureau s'affiche dans le navigateur, par le nom bureau.glsi.lan.", 1),
   ("33", "Services après redémarrage de l'infrastructure", [
      "systemctl is-active kea-dhcp4-server named ssh xrdp vnc-distant novnc",
      "sudo ss -tulnp | grep -E ':(22|53|67|3389|5902|6080)\\b'"],
    "Les six services sont actifs et démarrent seuls. Aucun port de service n'est ouvert sur 0.0.0.0.", 1),
  ]),
 ("7. Partage Windows « Direction » monté sur cli-linux",
  "Groupe direction et utilisateur dg sur Windows, dossier C:\\Partages\\Direction avec droits NTFS "
  "(administrateurs, SYSTEM, groupe direction) et droits de partage pour le groupe direction. SMBv1 est "
  "désactivé. cli-linux monte le partage de façon permanente par le nom pc-win.glsi.lan, avec des "
  "identifiants stockés dans un fichier protégé (droits 600), hors dépôt.",
  [
   ("34-35", "Groupe, utilisateur et droits NTFS", [
      "icacls C:\\Partages\\Direction", 'Get-LocalGroupMember -Group "direction"', 'Get-LocalUser -Name "dg"'],
    "Seuls direction (modification), SYSTEM et Administrateurs ont accès. dg est membre de direction.", 2),
   ("36", "SMBv1 désactivé et partage", [
      "Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force",
      "Get-SmbServerConfiguration | Select EnableSMB1Protocol, EnableSMB2Protocol, RequireSecuritySignature",
      'New-SmbShare -Name "Direction" -Path "C:\\Partages\\Direction" -FullAccess "direction"',
      "Get-SmbShare / Get-SmbShareAccess"],
    "SMBv1 est désactivé. Le partage Direction pointe sur le dossier et n'est accessible qu'au groupe "
    "direction.", 1),
   ("37", "Pare-feu et profil réseau", [
      'New-NetFirewallRule -DisplayName "SMB Direction (reseau hote uniquement)" -Direction Inbound '
      "-Protocol TCP -LocalPort 445 -RemoteAddress 192.168.56.0/24 -Action Allow",
      "Get-NetConnectionProfile | Select InterfaceAlias, NetworkCategory"],
    "Le port 445 n'est ouvert que pour 192.168.56.0/24 : le Wi-Fi de la box n'a pas accès au partage.", 1),
   ("38", "Installation de cifs-utils", ["sudo apt install cifs-utils -y"],
    "cli-linux n'a pas d'Internet : une carte NAT a été activée temporairement pour installer le paquet, "
    "puis retirée.", 1),
   ("39", "Montage depuis cli-linux", [
      "getent hosts pc-win.glsi.lan", "nc -zv pc-win.glsi.lan 445",
      "sudo chmod 600 /root/.smb-direction", "sudo ls -l /root/.smb-direction",
      "sudo mount -t cifs //pc-win.glsi.lan/Direction /mnt/direction -o credentials=/root/.smb-direction,"
      "vers=3.0,uid=khadyja,gid=khadyja", "touch /mnt/direction/test-cli-linux.txt && ls -l /mnt/direction"],
    "pc-win.glsi.lan se résout en 192.168.56.1, le port 445 répond, le fichier d'identifiants est en "
    "-rw------- (root) et l'écriture dans le partage fonctionne.", 1),
   ("40", "Fichier arrivé sur Windows", ["dir C:\\Partages\\Direction"],
    "Le fichier créé depuis cli-linux est présent dans le dossier Windows.", 1),
   ("41", "Montage permanent (/etc/fstab)", ["tail -n 2 /etc/fstab"],
    "La ligne fstab ne contient aucun mot de passe : seulement le chemin du fichier d'identifiants. Les "
    "options nofail et x-systemd.automount évitent de bloquer le démarrage si Windows est éteint.", 1),
  ]),
 ("8. Samba sur srv",
  "Partages projets, direction et homes selon la matrice des droits. Configuration de sécurité : SMB3 "
  "minimum, signature obligatoire, chiffrement exigé sur direction, aucun accès invité, écoute limitée "
  "au réseau hôte uniquement, NetBIOS désactivé.",
  [
   ("42", "Installation et services Samba", [
      "sudo apt install samba -y", "sudo systemctl disable --now nmbd", "sudo systemctl stop smbd",
      "sudo systemctl disable --now samba-ad-dc", "sudo systemctl mask samba-ad-dc",
      "systemctl is-enabled samba-ad-dc smbd nmbd"],
    "L'installation avait activé le contrôleur de domaine samba-ad-dc, inutile ici : il est désactivé et "
    "masqué. nmbd est désactivé, smbd est activé après écriture de la configuration.", 2),
   ("44", "Script d'application de la matrice : première exécution", [
      "chmod +x ~/smarttech/scripts/appliquer-matrice.py", "sudo ~/smarttech/scripts/appliquer-matrice.py"],
    "Groupes, utilisateurs, comptes Samba et dossiers sont créés ([+]).", 1),
   ("45", "Deuxième exécution : aucun doublon", ["sudo ~/smarttech/scripts/appliquer-matrice.py"],
    "Le script se relance sans erreur : tout est signalé « déjà présent » ([=]).", 1),
   ("46", "Vérification des groupes, comptes et dossiers", [
      "getent group glsi direction", "sudo pdbedit -L", "ls -ld /srv/samba/projets /srv/samba/direction"],
    "dg est dans glsi et direction, bouki et toto seulement dans glsi. Les trois comptes existent dans "
    "Samba. Les dossiers sont en drwxrws--- (setgid, groupe propriétaire glsi ou direction).", 1),
   ("47", "Configuration Samba (testparm)", ["testparm -s"],
    "Configuration valide : SMB3 minimum, signature obligatoire, interfaces limitées, et "
    "smb encrypt = required dans la section [direction].", 2),
   ("48", "Écoute et pare-feu", ["sudo systemctl enable --now smbd", "systemctl is-active smbd",
                                 "sudo ss -tlnp | grep -E ':(139|445)\\b'", "sudo ufw status"],
    "smbd écoute sur 127.0.0.1:445 et 192.168.56.10:445 (le [::1] est la boucle locale IPv6), pas sur "
    "0.0.0.0, et rien sur le port 139.", 1),
   ("49", "Mots de passe générés hors dépôt", ["sudo ls -l /etc/smarttech/mots-de-passe"],
    "Les mots de passe des comptes de test sont générés aléatoirement et rangés dans un fichier en 600 "
    "appartenant à root, hors du dépôt Git.", 1),
   ("50", "Tests d'accès manuels", [
      'sudo mount -t cifs //srv.glsi.lan/projets /mnt/test -o username=bouki,password="$(pw bouki)",vers=3.1.1,...',
      "... //srv.glsi.lan/direction ... username=bouki ...,seal", "... //srv.glsi.lan/direction ... username=dg ...,seal",
      "... //srv.glsi.lan/projets ... guest"],
    "bouki écrit dans projets mais est refusé sur direction (erreur 13). dg écrit dans direction en "
    "chiffré. L'accès invité est refusé.", 1),
   ("51-52", "Preuve du chiffrement avec tcpdump", [
      "sudo timeout 60 tcpdump -i enp0s8 -n -s0 -w /tmp/avant.pcap port 445   (écriture dans projets)",
      'sudo grep -a -c "SECRET-SMARTTECH" /tmp/avant.pcap',
      "sudo timeout 60 tcpdump -i enp0s8 -n -s0 -w /tmp/apres.pcap port 445   (écriture dans direction)",
      'sudo grep -a -c "SECRET-SMARTTECH" /tmp/apres.pcap'],
    "Avant (partage projets, sans chiffrement) : le texte confidentiel est retrouvé dans la capture "
    "réseau (1). Après (partage direction, chiffrement exigé) : le texte n'apparaît pas (0). Les fichiers "
    "pcap sont supprimés ensuite.", 2),
   ("53", "Signature et chiffrement dans smbstatus", ["ssh khadyja@srv.glsi.lan sudo -n /usr/bin/smbstatus -S"],
    "Sur le partage projets, la colonne Encryption vaut « - » et la colonne Signing AES-128-CMAC : la "
    "signature est active, le chiffrement non. Le test automatisé ne regarde que la colonne Encryption.", 1),
  ]),
 ("9. Automatisation, tests et dépôt Git",
  "Le script appliquer-matrice.py lit spec/matrice-droits.yaml. Le script lancer-tests.py, exécuté depuis "
  "cli-linux avec la commande tests-smarttech, génère ses tests de droits à partir du même fichier YAML.",
  [
   ("54-55", "Tests automatisés : 41 sur 41", ["tests-smarttech | tee ~/rapport-tests.txt",
                                               "grep -c ECHEC ~/rapport-tests.txt; tail -n 1 ~/rapport-tests.txt"],
    "DHCP (3), DNS (8), SSH (2), ports (8), droits (15), accès invité (3) et chiffrement (2) : 41 tests "
    "réussis, aucun échec.", 3),
   ("56", "Script PowerShell de configuration de Windows", [
      "powershell -ExecutionPolicy Bypass -File .\\configurer-windows.ps1"],
    "Le script est relançable : tout est déjà présent ([=]). Aucun mot de passe n'est écrit dans le "
    "fichier (il est demandé à la saisie, seulement si dg n'existe pas).", 1),
   ("57", "Aucun mot de passe dans le dépôt", [
      "sudo awk -F: '{print $2}' /etc/smarttech/mots-de-passe | while IFS= read -r p; do grep -rIlF -- \"$p\" "
      "~/smarttech/ && echo ALERTE; done; echo Verification terminee"],
    "Aucun mot de passe généré ne figure dans les fichiers du dépôt (la commande ne compare que, sans "
    "jamais les afficher).", 1),
   ("58", "Fichiers versionnés", ["git ls-files"],
    "kea-dhcp4.conf, les zones DNS, smb.conf, sshd_config, la matrice, les scripts et les tests sont "
    "versionnés.", 1),
   ("59-60", "Démonstration : ajout d'un utilisateur", [
      "git -C ~/smarttech diff", "sudo ~/smarttech/scripts/appliquer-matrice.py"],
    "Ajout de fatou (groupe glsi) dans la matrice, puis relance du script : seuls l'utilisateur et le "
    "compte Samba de fatou sont créés ([+]).", 2),
   ("61", "Tests après ajout : 50 sur 50", ["tests-smarttech"],
    "Les tests de fatou sont apparus sans modifier le script de tests : 50 tests réussis. L'utilisateur "
    "de démonstration a ensuite été supprimé et la matrice d'origine rétablie.", 1),
  ]),
 ("10. Difficultés rencontrées",
  "Quelques problèmes rencontrés pendant le TP, avec leur cause et leur correction. L'un d'eux est "
  "illustré ci-dessous.",
  [
   ("D1", "Erreur « Error connecting to user session » (xrdp)", ["sudo systemctl restart xrdp-sesman xrdp"],
    "Cause : une commande sed avait remplacé toutes les lignes port= de xrdp.ini, y compris celle du "
    "module Xorg. Correction : port=-1 partout, puis l'adresse 192.168.56.10 seulement sur la première "
    "ligne.", 1),
  ]),
]

ADRESSAGE = [
 ("Machine / nom", "Adresse", "Rôle"),
 ("pc-win.glsi.lan", "192.168.56.1 (hôte uniquement)", "Portable Windows 11, partage Direction, clients SSH/RDP/noVNC"),
 ("srv.glsi.lan", "192.168.56.10 (enp0s8)", "Kea, BIND9, SSH, xrdp, noVNC, Samba (carte 1 en pont pour Internet)"),
 ("cli-linux.glsi.lan", "192.168.56.50 (réservation Kea)", "Client Linux, monte le partage Windows, lance les tests"),
 ("fichiers.glsi.lan", "alias (CNAME) de srv", "Accès aux partages"),
 ("bureau.glsi.lan", "alias (CNAME) de srv", "RDP (3389) et noVNC (6080)"),
 ("Plage DHCP", "192.168.56.100 à 192.168.56.200", "Distribuée par Kea (domaine glsi.lan, DNS 192.168.56.10)"),
]
PORTS = [
 ("Port", "Service", "Écoute"),
 ("22", "SSH (clé uniquement)", "srv"),
 ("53", "DNS BIND9", "192.168.56.10 et localhost"),
 ("67", "DHCP Kea", "192.168.56.10 (enp0s8)"),
 ("445", "SMB Samba", "192.168.56.10 et localhost"),
 ("3389", "RDP xrdp", "192.168.56.10"),
 ("6080", "noVNC (websockify)", "192.168.56.10"),
 ("5902", "Session VNC", "127.0.0.1 seulement (fermé depuis le réseau)"),
 ("139", "NetBIOS", "fermé"),
]
MATRICE = [
 ("Utilisateur (groupes)", "projets", "direction (chiffré)", "Dossier personnel", "Dossier des autres"),
 ("bouki (glsi)", "écriture", "refusé", "écriture", "refusé"),
 ("toto (glsi)", "écriture", "refusé", "écriture", "refusé"),
 ("dg (glsi, direction)", "écriture", "écriture", "écriture", "refusé"),
]
SECURITE = [
 ("Exigence", "Mise en place", "Figure"),
 ("Kea jamais sur la carte en pont", "interfaces : enp0s8 seulement", "10-11"),
 ("SMB3 minimum", "server min protocol = SMB3 (clients en vers=3.1.1)", "47"),
 ("Signature obligatoire", "server signing = mandatory", "47, 53"),
 ("Chiffrement exigé sur direction", "smb encrypt = required", "47, 51-52"),
 ("Aucun accès invité", "map to guest = never, guest ok = no", "50, 54-55"),
 ("Samba limité au réseau hôte uniquement", "interfaces = lo 192.168.56.10/24, bind interfaces only", "47, 48"),
 ("SSH par clé uniquement", "01-cle-uniquement.conf", "22, 23"),
 ("RDP, noVNC et VNC limités", "xrdp et websockify sur 192.168.56.10, VNC sur 127.0.0.1", "24, 30-31"),
 ("SMBv1 désactivé sur Windows", "Set-SmbServerConfiguration", "36"),
 ("Aucun mot de passe dans le dépôt", "mots de passe générés dans /etc/smarttech (600), vérification", "49, 57, 58"),
 ("Identifiants de montage protégés", "fichier /root/.smb-direction en 600", "39, 41"),
]
TESTS = [
 ("Catégorie", "Tests", "Résultat"),
 ("DHCP (adresse, DNS et domaine reçus)", "3", "OK"),
 ("DNS (5 directs, 3 inverses)", "8", "OK"),
 ("SSH (clé acceptée, mot de passe refusé)", "2", "OK"),
 ("Ports (6 ouverts, 2 fermés sur srv ; 445 sur pc-win)", "8", "OK"),
 ("Droits (générés depuis le YAML)", "15", "OK"),
 ("Accès invité refusé", "3", "OK"),
 ("Chiffrement (projets non chiffré, direction chiffré)", "2", "OK"),
 ("Total", "41", "41/41 réussis"),
]
DIFFICULTES = [
 ("Problème", "Cause", "Solution"),
 ("xrdp : « Error connecting to user session »", "sed avait modifié toutes les lignes port=", "port=-1 partout puis adresse sur la 1re ligne"),
 ("RDP : écran noir", "session XFCE sans bus de session", "paquet dbus-x11 et .xsession avec dbus-launch"),
 ("VNC : écran :1 déjà pris", "session de la VM sur :1", "session de distant sur :2 (port 5902)"),
 ("noVNC : Authentication failure", "mot de passe VNC distinct du compte (8 caractères)", "vncpasswd puis redémarrage de la session"),
 ("mount : erreur 95 en vers=3.0", "Samba négocie SMB 3.1.1", "vers=3.1.1 pour les montages vers srv"),
 ("Écriture refusée après montage", "partage attribué à root", "options uid=khadyja,gid=khadyja"),
 ("Test « projets non chiffré » en échec", "la colonne Signing contient AES", "test limité à la colonne Encryption"),
 ("apt impossible sur cli-linux", "pas d'accès Internet", "carte NAT temporaire"),
 ("samba-ad-dc activé par l'installation", "service inutile", "désactivé et masqué"),
]
YAML = """groupes:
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
      proprietaire: ecriture"""

# ----------------------------------------------------------------------------
# Numerotation des figures
# ----------------------------------------------------------------------------
NUM = {}
n = 0
for _, _, figs in SECTIONS:
    for cle, *_ in figs:
        n += 1
        NUM[cle] = n


def refs(texte):
    return ", ".join(f"{NUM[c.strip()]}" for c in texte.split(","))


def fichiers(cle, k):
    return [f"{cle}_{i}.png" for i in range(1, k + 1)]


def existe(nom):
    return os.path.exists(os.path.join(IMG, nom))


# ----------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------
def md_table(rows):
    out = ["| " + " | ".join(rows[0]) + " |", "|" + "|".join(["---"] * len(rows[0])) + "|"]
    for r in rows[1:]:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def tables_securite_md():
    rows = [SECURITE[0]] + [(a, b, refs(c)) for a, b, c in SECURITE[1:]]
    return md_table(rows)


def generer_md():
    L = []
    L += [f"# {TITRE}", "",
          f"**Auteure :** {AUTEURE}  ", f"**Classe :** {CLASSE}  ", f"**Matière :** {MATIERE}  ",
          f"**Date :** {DATE}  ", f"**Environnement :** {ENVIRONNEMENT}", "",
          "## Objectif", "",
          "Faire fonctionner ensemble DHCP (Kea), DNS (BIND9), SSH, RDP et noVNC autour d'un nouveau "
          "service de partage de fichiers SMB/Samba pour la PME SMARTTECH (domaine glsi.lan), automatiser "
          "les tâches répétitives et prouver par des tests que tout fonctionne.", "",
          "## Architecture", ""]
    if existe("00_schema.png"):
        L += ["![Schéma de l'architecture](images/00_schema.png)", ""]
    L += ["## Plan d'adressage", "", md_table(ADRESSAGE), "", "## Ports et services", "", md_table(PORTS), "",
          "## Matrice des droits", "",
          "Le fichier `spec/matrice-droits.yaml` décrit qui accède à quoi. Le script `appliquer-matrice.py` "
          "et les tests en sont tous deux générés.", "", "```yaml", YAML, "```", "", md_table(MATRICE), "",
          "Partage Windows `Direction` (sur PC-WIN) : accès réservé au groupe `direction` (utilisateur `dg`), "
          "monté en permanence sur cli-linux.", "", "## Sécurité", "", tables_securite_md(), ""]
    for titre, intro, figs in SECTIONS:
        L += [f"## {titre}", "", intro, ""]
        for cle, ft, cmds, interp, k in figs:
            L += [f"### Figure {NUM[cle]} : {ft}", ""]
            L += ["```", "\n".join(cmds), "```", ""]
            for f in fichiers(cle, k):
                if existe(f):
                    L += [f"![Figure {NUM[cle]}](images/{f})", ""]
                else:
                    L += [f"> **Capture à ajouter :** `images/{f}`", ""]
            L += [f"**Interprétation :** {interp}", ""]
    L += ["## Rapport de tests", "",
          "Les 41 tests sont lancés par une seule commande depuis cli-linux (`tests-smarttech`). Le détail "
          "est dans [`rapport-tests.txt`](rapport-tests.txt) et sur les figures "
          f"{refs('54-55')}.", "", md_table(TESTS), "",
          "Après l'ajout d'un utilisateur dans la matrice, le nombre de tests augmente tout seul (50 sur "
          f"50 sur la figure {refs('61')}).", "", "## Difficultés rencontrées", "", md_table(DIFFICULTES), ""]
    with open(os.path.join(BASE, "rapport.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ----------------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------------
BLEU = colors.HexColor("#1f3b5c")
GRIS = colors.HexColor("#f2f4f7")
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], textColor=BLEU, fontSize=15, spaceBefore=12, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=BLEU, fontSize=11, spaceBefore=8, spaceAfter=3)
TXT = ParagraphStyle("t", parent=ss["Normal"], fontSize=9.5, leading=13, spaceAfter=4)
CMD = ParagraphStyle("c", parent=ss["Normal"], fontName="Courier", fontSize=7.4, leading=9.2,
                     backColor=GRIS, borderPadding=4, spaceAfter=6, wordWrap="CJK")
CAP = ParagraphStyle("cap", parent=ss["Normal"], fontSize=8, textColor=colors.HexColor("#555555"),
                     alignment=TA_CENTER, spaceAfter=6)
CELL = ParagraphStyle("cell", parent=ss["Normal"], fontSize=8.2, leading=10)
CELLH = ParagraphStyle("cellh", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
COUV = ParagraphStyle("couv", parent=ss["Title"], textColor=BLEU, fontSize=22, leading=27, alignment=TA_CENTER)


def para(t, st=TXT):
    return Paragraph(t, st)


def tableau(rows, widths):
    data = [[Paragraph(escape(c), CELLH if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLEU), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8c2cc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def image_pdf(nom, largeur_max=16.5 * cm, hauteur_max=19 * cm):
    chemin = os.path.join(IMG, nom)
    w, h = Image.open(chemin).size
    largeur = min(largeur_max, max(7.5 * cm, w * 0.55))
    hauteur = largeur * h / w
    if hauteur > hauteur_max:
        largeur, hauteur = largeur * hauteur_max / hauteur, hauteur_max
    return RLImage(chemin, width=largeur, height=hauteur)


def emplacement_vide(nom):
    t = Table([[Paragraph(f"Capture à insérer : images/{escape(nom)}", CAP)]], colWidths=[16 * cm], rowHeights=[2.2 * cm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, colors.grey, None, (3, 3)),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t


def pied(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.1 * cm, f"TP final SMARTTECH - {AUTEURE} - {CLASSE}")
    canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def generer_pdf():
    doc = SimpleDocTemplate(os.path.join(BASE, "rapport.pdf"), pagesize=A4, leftMargin=2 * cm,
                            rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title=TITRE, author=AUTEURE)
    S = []
    S += [Spacer(1, 3 * cm), para(escape(TITRE), COUV), Spacer(1, 1 * cm)]
    for lib, val in (("Auteure", AUTEURE), ("Classe", CLASSE), ("Matière", MATIERE), ("Date", DATE),
                     ("Environnement", ENVIRONNEMENT)):
        S.append(para(f"<b>{lib} :</b> {escape(val)}"))
    S += [Spacer(1, 0.6 * cm), para("Objectif", H1),
          para("Faire fonctionner ensemble DHCP (Kea), DNS (BIND9), SSH, RDP et noVNC autour d'un nouveau "
               "service de partage de fichiers SMB/Samba pour la PME SMARTTECH (domaine glsi.lan), "
               "automatiser les tâches répétitives et prouver par des tests que tout fonctionne."),
          para("Architecture", H1)]
    if existe("00_schema.png"):
        S.append(image_pdf("00_schema.png", 17 * cm, 11 * cm))
    S += [KeepTogether([para("Plan d'adressage", H1), tableau(ADRESSAGE, [3.6 * cm, 5 * cm, 8.4 * cm])]),
          KeepTogether([para("Ports et services", H1), tableau(PORTS, [2 * cm, 6 * cm, 9 * cm])]),
          para("Matrice des droits", H1),
          para("Le fichier spec/matrice-droits.yaml décrit qui accède à quoi. Le script appliquer-matrice.py "
               "et les tests en sont tous deux générés."),
          Paragraph(escape(YAML).replace("\n", "<br/>").replace(" ", "&nbsp;"), CMD),
          tableau(MATRICE, [4 * cm, 2.6 * cm, 3.4 * cm, 3.6 * cm, 3.4 * cm]),
          para("Partage Windows « Direction » (sur PC-WIN) : accès réservé au groupe direction (utilisateur dg), "
               "monté en permanence sur cli-linux."),
          KeepTogether([para("Sécurité", H1),
                        tableau([SECURITE[0]] + [(a, b, "Fig. " + refs(c)) for a, b, c in SECURITE[1:]],
                                [5.2 * cm, 9.2 * cm, 2.6 * cm])]),
          PageBreak()]
    for titre, intro, figs in SECTIONS:
        S += [para(escape(titre), H1), para(escape(intro))]
        for cle, ft, cmds, interp, k in figs:
            tete = [para(f"Figure {NUM[cle]} : {escape(ft)}", H2),
                    Paragraph("<br/>".join(escape(c) for c in cmds), CMD)]
            noms = fichiers(cle, k)
            premiere = image_pdf(noms[0]) if existe(noms[0]) else emplacement_vide(noms[0])
            S.append(KeepTogether(tete + [premiere]))
            for nom in noms[1:]:
                S += [Spacer(1, 4), image_pdf(nom) if existe(nom) else emplacement_vide(nom)]
            S += [Spacer(1, 4), para(f"<b>Interprétation :</b> {escape(interp)}")]
    S += [PageBreak(), para("Rapport de tests", H1),
          para("Les 41 tests sont lancés par une seule commande depuis cli-linux (tests-smarttech) et "
               f"détaillés sur les figures {refs('54-55')} (fichier rapport-tests.txt dans le dépôt)."),
          tableau(TESTS, [10 * cm, 2.5 * cm, 4.5 * cm]), Spacer(1, 6),
          para(f"Après l'ajout d'un utilisateur dans la matrice, le nombre de tests augmente tout seul "
               f"(50 sur 50, figure {refs('61')})."),
          para("Difficultés rencontrées", H1), tableau(DIFFICULTES, [5.4 * cm, 5.6 * cm, 6 * cm])]
    doc.build(S, onFirstPage=pied, onLaterPages=pied)


if __name__ == "__main__":
    generer_md()
    generer_pdf()
    print("rapport.md et rapport.pdf generes")
