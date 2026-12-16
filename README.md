# TP final SMARTTECH : DHCP, DNS, SSH, RDP, noVNC et partage SMB/Samba

Projet de **Khadyja Camara (L3GLSI-C)**, Services Réseaux Avancés, ESP-UCAD. La PME SMARTTECH
(domaine `glsi.lan`) dispose d'un serveur `srv` qui fournit DHCP, DNS, SSH, RDP, noVNC et un partage de
fichiers Samba. Un partage Windows (`Direction`) est monté sur `cli-linux`. Tout est automatisé et testé.

Le rapport complet (schéma, plan d'adressage, matrice des droits, captures, rapport de tests) est dans
[`docs/rapport.md`](docs/rapport.md) et [`docs/rapport.pdf`](docs/rapport.pdf).

## Architecture

![Schéma](docs/images/00_schema.png)

| Machine | Adresse | Rôle |
|---|---|---|
| PC-WIN (`pc-win.glsi.lan`) | 192.168.56.1 (hôte uniquement) | Windows 11, partage `Direction`, clients SSH/RDP/noVNC |
| `srv` (`srv.glsi.lan`) | 192.168.56.10 (carte 2) + carte 1 en pont | Kea, BIND9, SSH, xrdp, noVNC, Samba |
| `cli-linux` | 192.168.56.50 (réservation Kea) | Client, monte `Direction`, lance les tests |

Alias DNS : `fichiers.glsi.lan` et `bureau.glsi.lan` pointent vers `srv`.
**Règle absolue : Kea n'écoute jamais sur la carte en pont** (il n'écoute que sur `enp0s8`).

## Contenu du dépôt

```
README.md
spec/matrice-droits.yaml        qui accède à quoi (lecture ou écriture)
scripts/appliquer-matrice.py    crée ou met à jour utilisateurs, groupes, comptes Samba, dossiers
scripts/configurer-windows.ps1  configure le partage Direction sur PC-WIN
scripts/retablir-windows.ps1    remet PC-WIN en état (fin de TP)
scripts/tests-smarttech.sh      commande de test à installer sur cli-linux
tests/lancer-tests.py           tests automatisés (droits générés depuis le YAML)
conf/kea-dhcp4.conf             Kea
conf/dns/                       zones glsi.lan et inverse, options BIND
conf/smb.conf                   Samba
conf/ssh/                       sshd_config et 01-cle-uniquement.conf
conf/xrdp.ini, conf/systemd/    xrdp, services noVNC et session VNC
docs/                           rapport (.md et .pdf), rapport-tests.txt, captures
```

## Utilisation

### Appliquer la matrice des droits (sur `srv`)

```bash
sudo ~/smarttech/scripts/appliquer-matrice.py
```

Le script est relançable sans erreur ni doublon (`[+]` pour une création, `[=]` pour un élément déjà
présent). Les mots de passe des comptes sont **générés aléatoirement** et rangés dans
`/etc/smarttech/mots-de-passe` (droits 600, propriétaire root, **hors du dépôt**).

### Lancer tous les tests (sur `cli-linux`)

```bash
tests-smarttech
```

Une seule commande vérifie : l'adresse, le DNS et le domaine reçus par DHCP, les résolutions DNS, l'accès
SSH par clé, les ports ouverts et fermés, chaque ligne de la matrice (tests **générés depuis le YAML**),
le refus de l'accès invité et le chiffrement sur `direction`. Résultat attendu : `41/41 tests reussis`.

Installation de la commande sur `cli-linux` :

```bash
sudo install -m 755 scripts/tests-smarttech.sh /usr/local/bin/tests-smarttech
```

### Ajouter un utilisateur en direct

1. Ajouter l'utilisateur dans `spec/matrice-droits.yaml` (nom et groupes).
2. Sur `srv` : `sudo ~/smarttech/scripts/appliquer-matrice.py`
3. Sur `cli-linux` : `tests-smarttech` (les tests du nouvel utilisateur apparaissent tout seuls).

### Windows (PowerShell administrateur)

```powershell
powershell -ExecutionPolicy Bypass -File .\configurer-windows.ps1   # configuration, relançable
powershell -ExecutionPolicy Bypass -File .\retablir-windows.ps1     # remise en état (fin de TP)
```

## Sécurité

- SMB3 minimum, signature obligatoire, chiffrement exigé sur `direction`, aucun accès invité.
- Samba écoute seulement sur `192.168.56.10` (et localhost), NetBIOS désactivé.
- SSH par clé uniquement. xrdp et noVNC écoutent seulement sur `192.168.56.10`. La session VNC n'écoute
  que sur `127.0.0.1`.
- SMBv1 désactivé sur Windows. Le pare-feu Windows n'autorise SMB que depuis `192.168.56.0/24`.
- **Aucun mot de passe dans le dépôt, les captures ou le rapport.** Les identifiants de montage de
  `cli-linux` sont dans un fichier en 600 ; `/etc/fstab` ne contient que son chemin.

## Choix de conception

- Kea stocke ses baux dans un fichier (`memfile`) : aucun mot de passe de base de données à versionner.
- Les clients Linux montent les partages de `srv` en `vers=3.1.1` (version négociée par Samba).
- Le script de tests récupère à chaque lancement la matrice sur `srv`, et lit le fichier des mots de
  passe générés par une règle sudo limitée à `smbstatus -S` et à la lecture de ce fichier.

## Fin de TP

- Sur Windows : `retablir-windows.ps1` (supprime partage, règles pare-feu et NRPT, utilisateur `dg`,
  groupe `direction`, dossier `C:\Partages`).
- Sur `srv` : supprimer la règle de test `sudo rm /etc/sudoers.d/smarttech-tests` et les fichiers de
  capture réseau (`/tmp/*.pcap`).
