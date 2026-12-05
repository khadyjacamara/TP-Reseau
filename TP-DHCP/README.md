# TP : Serveur DHCP avec Kea et base de données MariaDB

**Cours :** Services réseaux avancés
**Établissement :** DGI-ESP / UCAD, L3 GLSI, 2026-2027
**Auteure :** Khadyja Camara (travail individuel)

---

## 1. Objectif

Le TP demande de réaliser trois choses :

1. Créer **3 machines virtuelles** reliées par un réseau interne.
2. Configurer, sur l'une d'elles, un **serveur DHCP** capable de fournir les paramètres TCP/IP aux deux autres machines.
3. Configurer une **base de données** pour que le serveur y enregistre l'adresse IP, l'adresse MAC et le bail de chaque client.

### Environnement

| Élément | Choix |
|---------|-------|
| Hyperviseur | VirtualBox |
| Machines | `dyjub` (serveur DHCP), `client1` et `client3` (clients) |
| Système | Ubuntu 24.04 |
| Serveur DHCP | Kea DHCPv4 2.4.1 |
| Base de données | MariaDB 10.11 |

### État d'avancement

| Étape | État |
|-------|------|
| Création des 3 machines et du réseau interne | Réalisée |
| Installation de Kea et de MariaDB | Réalisée |
| Création et initialisation de la base de données `kea` | Réalisée |
| Configuration du serveur DHCP Kea | Réalisée, le service écoute sur `enp0s8` |
| Attribution d'une adresse aux clients (échange DORA) | Réalisée (voir section 8) |
| Vérification des baux dans la base de données | Réalisée (voir section 8) |

---

## 2. Rappels théoriques

### 2.1 Le rôle du DHCP

Le protocole DHCP donne automatiquement à une machine ses paramètres réseau. Le serveur fournit :

1. l'adresse IP ;
2. le masque de sous-réseau ;
3. la passerelle (GW) ;
4. la plage d'adresses disponibles (pool) ;
5. la durée du bail.

Il peut aussi donner des options comme le serveur DNS, le serveur TFTP ou le serveur FTP.

### 2.2 Le serveur Kea

Kea propose deux services : `kea-dhcp4-server` pour l'IPv4 et `kea-dhcp6-server` pour l'IPv6. Kea peut identifier un client de deux façons : par son **adresse IP** et par son **adresse MAC** (celle de l'interface réseau, Wi-Fi ou Ethernet).

### 2.3 L'échange DORA

Quand un client demande une adresse, quatre messages sont échangés :

| Message | Sens | Rôle |
|---------|------|------|
| **D**iscover | client → réseau | Le client cherche un serveur DHCP |
| **O**ffer | serveur → client | Le serveur propose une adresse |
| **R**equest | client → serveur | Le client demande l'adresse proposée |
| **A**cknowledge | serveur → client | Le serveur confirme et fixe le bail |

---

## 3. Architecture réseau

Les trois machines sont reliées par un réseau interne VirtualBox nommé `reseau-dhcp`. Le serveur a en plus une carte en NAT pour accéder à Internet.

| Machine | Carte 1 | Carte 2 |
|---------|---------|---------|
| Serveur `dyjub` | NAT (`enp0s3`), accès à Internet | Réseau interne `reseau-dhcp` (`enp0s8`), adresse fixe `192.168.100.1/24` |
| Clients | Réseau interne `reseau-dhcp` (`enp0s3`), adresse à obtenir par DHCP | Accès à Internet par le réseau local (`enp0s8`, adresse en `192.168.1.x`) |

Plan d'adressage du réseau interne :

| Paramètre | Valeur |
|-----------|--------|
| Réseau | `192.168.100.0/24` |
| Passerelle | `192.168.100.1` |
| Plage d'adresses distribuées | `192.168.100.100` à `192.168.100.200` |
| DNS | `8.8.8.8` et `8.8.4.4` |
| Nom de domaine | `glsi.local` |

### 3.1 Les machines virtuelles

![Les trois machines dans VirtualBox](images/01-virtualbox-machines.png)

### 3.2 Cartes réseau du serveur

La carte 1 est en NAT :

![Serveur, carte 1 en NAT](images/02-serveur-adaptateur-nat.png)

La carte 2 est sur le réseau interne `reseau-dhcp` :

![Serveur, carte 2 en réseau interne](images/03-serveur-adaptateur-reseau-interne.png)

### 3.3 Carte réseau d'un client

Les clients ont leur première carte sur le même réseau interne `reseau-dhcp` :

![Client, carte 1 en réseau interne](images/04-client-adaptateur-reseau-interne.png)

---

## 4. Préparation du serveur

### 4.1 Vérification du réseau et d'Internet

```bash
ip -br a
ip route
ping -c 3 8.8.8.8
```

Le serveur a accès à Internet par `enp0s3` (passerelle `10.0.2.2`, 0 % de perte).

![Vérification du réseau](images/05-verification-reseau-internet.png)

### 4.2 Adresse fixe sur l'interface du réseau interne

Un serveur DHCP doit avoir une adresse fixe. J'ai configuré `enp0s8` avec NetworkManager :

```bash
sudo nmcli con add type ethernet ifname enp0s8 con-name lan-dhcp ipv4.method manual ipv4.addresses 192.168.100.1/24
sudo nmcli con up lan-dhcp
ip -br a
```

L'interface `enp0s8` porte maintenant l'adresse `192.168.100.1/24`.

![Adresse fixe sur enp0s8](images/06-ip-statique-enp0s8.png)

### 4.3 Installation de Kea et de MariaDB

```bash
sudo apt install kea-dhcp4-server mariadb-server kea-admin -y
kea-dhcp4 -V
sudo systemctl status kea-dhcp4-server --no-pager
```

Kea est en version 2.4.1, avec le support de MySQL/MariaDB. Le service est `active (running)`.

![Version de Kea et état du service](images/07-kea-version-statut.png)

---

## 5. Base de données

Kea enregistre les baux dans une base MariaDB.

### 5.1 Création de la base et de l'utilisateur

```bash
sudo mariadb -e "CREATE DATABASE kea; CREATE USER 'kea'@'localhost' IDENTIFIED BY 'Passe123'; GRANT ALL PRIVILEGES ON kea.* TO 'kea'@'localhost'; FLUSH PRIVILEGES; SET GLOBAL log_bin_trust_function_creators=1; SHOW VARIABLES LIKE 'log_bin_trust_function_creators';"
```

Cette commande crée la base `kea`, l'utilisateur `kea` avec tous les droits sur cette base, et active l'option `log_bin_trust_function_creators`. Cette option est nécessaire pour que le script de Kea puisse créer ses fonctions dans la base. Elle vaut bien `ON`.

> Le mot de passe `Passe123` est un mot de passe de test, utilisé uniquement pour ce TP.

![Création de la base kea](images/08-creation-base-kea.png)

### 5.2 Initialisation des tables

```bash
sudo kea-admin db-init mysql -u kea -p 'Passe123' -n kea
```

Kea crée toutes ses tables (version du schéma 19.0).

![Initialisation de la base](images/09-kea-admin-db-init.png)

### 5.3 Vérification des tables

```bash
mariadb -u kea -p'Passe123' kea -e "SHOW TABLES; DESCRIBE lease4;"
```

Le résultat liste les tables de la base, dont `lease4`, qui contient les baux IPv4.

![Début de la liste des tables](images/10-tables-kea-debut.png)

![La table lease4 dans la liste](images/11-tables-kea-lease4.png)

La table `lease4` contient notamment `address` (adresse IP), `hwaddr` (adresse MAC), `valid_lifetime` (durée du bail), `expire` (date d'expiration), `subnet_id` et `hostname`. Elle répond donc à la consigne : stocker l'adresse IP, l'adresse MAC et le bail.

![Structure de la table lease4](images/12-describe-lease4.png)

---

## 6. Configuration du serveur DHCP Kea

### 6.1 Fichier de configuration

Avant toute modification, j'ai fait une copie de sauvegarde du fichier d'origine, puis édité le fichier :

```bash
sudo su root
cd /etc/kea
cp kea-dhcp4.conf kea-dhcp4.conf.old
nano kea-dhcp4.conf
```

Contenu de `/etc/kea/kea-dhcp4.conf` :

```json
{
"Dhcp4": {
  "interfaces-config": { "interfaces": [ "enp0s8" ] },
  "lease-database": { "type": "mysql", "name": "kea", "user": "kea", "password": "Passe123", "host": "127.0.0.1" },
  "valid-lifetime": 3600,
  "renew-timer": 1800,
  "rebind-timer": 3150,
  "match-client-id": false,
  "subnet4": [ {
    "id": 1,
    "subnet": "192.168.100.0/24",
    "pools": [ { "pool": "192.168.100.100 - 192.168.100.200" } ],
    "option-data": [
      { "name": "routers", "data": "192.168.100.1" },
      { "name": "domain-name-servers", "data": "8.8.8.8, 8.8.4.4" },
      { "name": "domain-name", "data": "glsi.local" }
    ]
  } ]
}
}
```

Explication des principaux paramètres :

| Paramètre | Rôle |
|-----------|------|
| `interfaces` | Kea écoute uniquement sur `enp0s8`, l'interface du réseau interne |
| `lease-database` | Les baux sont stockés dans la base MariaDB `kea` |
| `valid-lifetime` | Durée du bail : 3600 secondes (1 heure) |
| `renew-timer` / `rebind-timer` | Moment où le client renouvelle son bail (1800 s) et où il cherche un autre serveur (3150 s) |
| `match-client-id` | `false` : les clients sont identifiés par leur adresse MAC |
| `subnet` et `pool` | Le réseau `192.168.100.0/24` et les adresses de `.100` à `.200` |
| `routers` | La passerelle remise aux clients |
| `domain-name-servers` et `domain-name` | Les DNS et le nom de domaine `glsi.local` |

![Fichier de configuration de Kea](images/13-kea-dhcp4-conf.png)

### 6.2 Démarrage du service

```bash
sudo systemctl restart kea-dhcp4-server
sudo systemctl status kea-dhcp4-server --no-pager
```

Le service est `active (running)`.

![Redémarrage et état du service](images/14-kea-redemarrage-statut.png)

### 6.3 Conflit avec un autre serveur DHCP

Pour éviter tout conflit, il ne doit y avoir qu'un seul serveur DHCP qui écoute sur le port 67. J'ai vérifié quels programmes utilisaient ce port :

```bash
sudo ss -lunp | grep -E ':67\b'
pgrep -a kea-dhcp4
pgrep -a dnsmasq
pgrep -a dhcpd
```

Le port 67 était occupé par le processus `dhcpd` du paquet `isc-dhcp-server`, installé sur la machine. Je l'ai arrêté et désactivé :

```bash
sudo systemctl disable --now isc-dhcp-server
```

![Port 67 occupé par un autre serveur DHCP](images/15-conflit-port-67.png)

### 6.4 Vérification du démarrage de Kea

Après un nouveau redémarrage, les journaux confirment que Kea écoute sur `enp0s8` et qu'il est démarré :

```bash
sudo systemctl restart kea-dhcp4-server
sudo journalctl -u kea-dhcp4-server --since "1 minute ago" --no-pager -o cat | grep -iE "listening|OPEN_SOCKET|no interface|started"
```

![Kea écoute sur enp0s8](images/16-kea-ecoute-enp0s8.png)

Le port 67 est maintenant utilisé par `kea-dhcp4`, sur l'adresse `192.168.100.1` :

```bash
sudo ss -lunp | grep -E ':67\b'
```

![Port 67 utilisé par Kea](images/17-port-67-kea.png)

Le journal en direct montre que Kea a ouvert la base de données (`mysql`, base `kea`), ajouté le sous-réseau `192.168.100.0/24` et démarré :

```bash
sudo journalctl -fu kea-dhcp4-server
```

![Journal de Kea](images/18-journal-kea.png)

---

## 7. Préparation du test avec les clients

### 7.1 Observation du trafic DHCP

Sur le serveur, j'ai lancé une capture du trafic DHCP (ports 67 et 68) pour observer l'échange DORA :

```bash
sudo tcpdump -l -i enp0s8 -n -v 'udp port 67 or udp port 68' | grep -E "DHCP-Message|Your-IP|Client-Ethernet"
```

![Capture du trafic DHCP en attente](images/19-tcpdump.png)

> Sur cette capture, la commande avait été lancée sans l'option `-E` de `grep` : sans elle, le `|` du motif n'est pas lu comme un « ou » et le filtre ne fonctionne pas. J'ai relancé la commande avec `-E`, comme indiqué ci-dessus (voir section 8.3).

### 7.2 État des clients avant l'attribution

Sur les deux clients, l'interface du réseau interne (`enp0s3`) est active mais **n'a pas encore d'adresse IP** : c'est l'état de départ avant l'échange DORA. L'interface `enp0s8` (adresse en `192.168.1.x`) donne l'accès à Internet. Les deux clients affichent le même nom d'hôte que le serveur (`dyjub`).

Premier client, interface `enp0s3` d'adresse MAC `08:00:27:aa:95:86` :

![Premier client avant DHCP](images/20-client-1-avant-dhcp.png)

Second client, interface `enp0s3` d'adresse MAC `08:00:27:99:f5:79` :

![Second client avant DHCP](images/21-client-2-avant-dhcp.png)

---

## 8. Attribution des adresses et vérification des baux

### 8.1 Obtention d'une adresse par DHCP sur les clients

Sur chaque client, j'ai créé une connexion en mode automatique (DHCP) sur l'interface `enp0s3`, celle du réseau interne, puis je l'ai activée :

```bash
sudo nmcli con add type ethernet ifname enp0s3 con-name dhcp-client ipv4.method auto
sudo nmcli con up dhcp-client
```

L'option `ipv4.method auto` indique à NetworkManager de demander son adresse à un serveur DHCP : c'est ce qui déclenche l'échange DORA avec Kea.

Premier client :

![Premier client, activation de la connexion DHCP](images/22-client-1-activation-dhcp.png)

Second client :

![Second client, activation de la connexion DHCP](images/23-client-2-activation-dhcp.png)

### 8.2 Configuration reçue par les clients

J'ai ensuite vérifié sur chaque client l'adresse obtenue, la route et les paramètres DNS :

```bash
ip -br a
ip route
resolvectl status enp0s3 | head -n 12
```

Les deux clients ont reçu une adresse dans la plage `192.168.100.100 - 192.168.100.200`, la passerelle `192.168.100.1`, les DNS `8.8.8.8` et `8.8.4.4` et le domaine `glsi.local`, conformément à la configuration de Kea.

| Client | Adresse MAC (`enp0s3`) | Adresse IP obtenue | Passerelle | DNS | Domaine |
|--------|------------------------|--------------------|------------|-----|---------|
| Premier client | `08:00:27:aa:95:86` | `192.168.100.101/24` | `192.168.100.1` | `8.8.8.8`, `8.8.4.4` | `glsi.local` |
| Second client | `08:00:27:99:f5:79` | `192.168.100.102/24` | `192.168.100.1` | `8.8.8.8`, `8.8.4.4` | `glsi.local` |

La route par défaut passant par `enp0s8` (métrique 101) reste prioritaire sur celle de `enp0s3` (métrique 20102) : l'accès à Internet des clients ne change donc pas.

Premier client :

![Premier client après DHCP](images/24-client-1-apres-dhcp.png)

Second client :

![Second client après DHCP](images/25-client-2-apres-dhcp.png)

### 8.3 Observation de l'échange DORA sur le serveur

La capture `tcpdump` du serveur (section 7.1) a enregistré les messages DHCP échangés. Pour le premier client (`08:00:27:aa:95:86`), on retrouve les quatre messages dans l'ordre : `Discover`, `Offer` avec `Your-IP 192.168.100.101`, `Request`, puis `ACK`.

| Message | Observé sur la capture |
|---------|------------------------|
| **D**iscover | Le client cherche un serveur DHCP |
| **O**ffer | Le serveur propose l'adresse `192.168.100.101` |
| **R**equest | Le client demande l'adresse `192.168.100.101` |
| **A**cknowledge | Le serveur confirme l'adresse (`ACK`) |

Avant le `Discover`, la capture montre plusieurs `Request` refusés par un `NACK` : le serveur refuse la demande et le client recommence alors par un `Discover`. Après le premier `ACK`, un second `Request` suivi d'un `ACK` confirme à nouveau la même adresse. Le `Request` du second client (`08:00:27:99:f5:79`) pour `192.168.100.102` apparaît en bas de la capture.

![Échange DORA observé avec tcpdump](images/26-tcpdump-dora.png)

### 8.4 Vérification des baux dans la base de données

Enfin, j'ai interrogé la table `lease4` de la base `kea` pour vérifier que le serveur enregistre bien l'adresse IP, l'adresse MAC et le bail de chaque client :

```bash
mariadb -u kea -p'Passe123' kea -e "SELECT INET_NTOA(address) AS ip, HEX(hwaddr) AS mac, valid_lifetime, expire FROM lease4;"
```

La requête renvoie deux lignes, une par client :

| Adresse IP | Adresse MAC | Durée du bail | Expiration du bail |
|------------|-------------|---------------|--------------------|
| `192.168.100.101` | `080027AA9586` (`08:00:27:aa:95:86`) | 3600 s | 2026-12-05 19:36:53 |
| `192.168.100.102` | `08002799F579` (`08:00:27:99:f5:79`) | 3600 s | 2026-12-05 19:28:24 |

Les adresses MAC de la base correspondent à celles des deux clients (section 7.2), et la durée du bail est celle de `valid-lifetime` dans la configuration de Kea (3600 secondes). La base de données remplit donc la consigne du TP : elle stocke l'adresse IP, l'adresse MAC et le bail.

![Baux enregistrés dans la table lease4](images/27-baux-lease4.png)

---

## 9. Problèmes rencontrés

| Problème | Cause | Solution |
|----------|-------|----------|
| Le port 67 était déjà utilisé | Le serveur `isc-dhcp-server` tournait sur la machine et empêchait Kea de démarrer correctement | `sudo systemctl disable --now isc-dhcp-server` |

**Point d'attention :** avant d'initialiser la base avec `kea-admin db-init`, il faut activer l'option `log_bin_trust_function_creators` de MariaDB (`SET GLOBAL log_bin_trust_function_creators=1;`), comme indiqué dans la consigne du TP.

---

## 10. Conclusion

J'ai créé les trois machines virtuelles sur un réseau interne, donné une adresse fixe au serveur, installé Kea et MariaDB, créé et initialisé la base de données, puis configuré et démarré le serveur DHCP, qui écoute sur `enp0s8` avec la plage `192.168.100.100 - 192.168.100.200`. J'ai ensuite testé l'attribution : les deux clients ont obtenu par DHCP une adresse de la plage (`192.168.100.101` et `192.168.100.102`), avec la passerelle `192.168.100.1`, les DNS `8.8.8.8` et `8.8.4.4` et le domaine `glsi.local`. L'échange DORA (Discover, Offer, Request, ACK) a été observé avec `tcpdump`, et la table `lease4` contient bien l'adresse IP, l'adresse MAC et le bail de chacun des deux clients. Les trois objectifs du TP sont donc atteints. La principale difficulté a été le conflit sur le port 67 avec `isc-dhcp-server`, résolu en arrêtant et en désactivant ce service.
