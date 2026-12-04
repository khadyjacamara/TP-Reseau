# TP : Configuration et utilisation de Remote Desktop Protocol (RDP)

**Cours :** Services réseaux avancés
**Enseignant :** Dr GUEYE
**Établissement :** DGI-ESP / UCAD, L3 GLSI, 2026-2027
**Auteure :** Khadyja Camara (travail individuel)

---

## 1. Objectif et environnement

L'objectif du TP est de configurer le protocole RDP pour accéder à un ordinateur Windows à distance, de manière sécurisée.

| Élément | Choix |
|---------|-------|
| Serveur RDP | PC Windows 11 Professionnel (machine hôte), nom `DESKTOP-RUJELOJ` |
| Adresse IP du serveur | `172.20.10.3` (réseau Wi-Fi) |
| Client RDP | Machine virtuelle Ubuntu 24.04 (VirtualBox), avec Remmina |

### État d'avancement

| Partie du TP | État |
|--------------|------|
| Partie 1 : activer le Bureau à distance sur le serveur Windows | Réalisée |
| Partie 2 : connexion depuis un client Windows | Non réalisée |
| Partie 3 : connexion depuis un client Linux (Remmina) | Réalisée |
| Partie 4 : RDP sous VirtualBox | Non réalisée |

---

## 2. Partie 1 : activer le Bureau à distance sur le serveur Windows

### 2.1 Vérification de la version de Windows

Le serveur RDP exige Windows Professionnel, Entreprise ou Éducation : l'édition Famille ne peut pas servir de serveur RDP. Mon PC est sous **Windows 11 Professionnel**, ce qui convient.

![Version de Windows](images/01-version-windows.png)

### 2.2 Activation du Bureau à distance

J'ai activé l'option dans **Paramètres → Système → Bureau à distance**. L'écran indique le nom du PC à utiliser pour se connecter (`DESKTOP-RUJELOJ`).

![Bureau à distance activé](images/02-bureau-distance-active.png)

### 2.3 Adresse IP du serveur

J'ai relevé l'adresse IP du PC avec la commande :

```powershell
ipconfig
```

L'adresse IPv4 de la carte Wi-Fi est **172.20.10.3**.

![Adresse IP du serveur](images/03-ipconfig.png)

### 2.4 Utilisateurs autorisés

Par défaut, seuls les administrateurs peuvent se connecter en RDP. La fenêtre « Utilisateurs du Bureau à distance » montre que mon compte (`7MAKSACOD PC`) a déjà accès. Aucun autre utilisateur n'a été ajouté.

![Utilisateurs du Bureau à distance](images/04-utilisateur-rdp.png)

### 2.5 Pare-feu

Dans les applications autorisées par le Pare-feu Windows Defender, j'ai vérifié que **Bureau à distance** et **Bureau à distance (WebSocket)** sont cochés pour les réseaux privés et publics.

![Règles du pare-feu](images/05-pare-feu.png)

---

## 3. Partie 2 : connexion depuis un client Windows

Cette partie n'a pas été réalisée. Elle consiste à se connecter au serveur avec l'outil « Connexion Bureau à distance » de Windows. J'ai utilisé directement un client Linux (partie 3).

---

## 4. Partie 3 : connexion depuis un client Linux

Le client est ma machine virtuelle Ubuntu `dyjub`. Elle est sur le même réseau Wi-Fi que le PC Windows (adresse `172.20.10.x`).

### 4.1 Installation de Remmina

```bash
sudo apt update
sudo apt install remmina remmina-plugin-rdp
```

![Installation de Remmina](images/06-install-remmina.png)

### 4.2 Test d'accès au port RDP

Avant de configurer Remmina, j'ai vérifié que le port 3389 du serveur (celui de RDP) est joignable depuis la VM :

```bash
nc -zv 172.20.10.3 3389
```

Le résultat `Connection to 172.20.10.3 3389 port [tcp/ms-wbt-server] succeeded!` confirme que le serveur RDP est accessible.

![Test du port 3389](images/07-test-port-3389.png)

### 4.3 Configuration de la connexion dans Remmina

Dans Remmina, j'ai créé une nouvelle connexion avec :

- **Protocole :** RDP — Remote Desktop Protocol
- **Serveur :** `172.20.10.3`
- **Nom d'utilisateur et mot de passe :** ceux d'un compte autorisé sur le PC Windows

![Configuration de la connexion Remmina](images/08-remmina-config.png)

La connexion « Connexion rapide » apparaît dans la liste des connexions, avec le protocole RDP et l'adresse du serveur.

![Liste des connexions Remmina](images/09-remmina-liste.png)

### 4.4 Certificat du serveur

À la première connexion, Remmina affiche le certificat du serveur (sujet `CN = DESKTOP-RUJELOJ`) et demande de l'accepter. J'ai répondu **Oui**.

![Certificat du serveur](images/10-certificat.png)

### 4.5 Prise de contrôle à distance

La connexion s'établit : le bureau du PC Windows s'affiche dans la fenêtre Remmina. Comme je contrôle à distance le PC qui affiche lui-même la machine virtuelle, l'image se répète à l'infini (effet « miroir »). C'est normal, et cela montre que le contrôle à distance fonctionne.

![Bureau Windows distant dans Remmina](images/11-bureau-windows-distant.png)

---

## 5. Partie 4 : RDP sous VirtualBox

Cette partie n'a pas été réalisée. Elle consiste à activer le serveur de bureau à distance intégré à VirtualBox (port 3389, onglet « Écran → Bureau à distance » dans la configuration de la VM), puis à se connecter à la VM avec le client « Connexion Bureau à distance » de Windows en utilisant l'adresse IP de la machine physique.

---

## 6. Récapitulatif des commandes utilisées

| Étape | Commande |
|-------|----------|
| Adresse IP du serveur Windows | `ipconfig` |
| Installation du client Linux | `sudo apt install remmina remmina-plugin-rdp` |
| Test du port RDP | `nc -zv 172.20.10.3 3389` |

---

## 7. Difficultés rencontrées

Aucune difficulté technique particulière n'a bloqué la partie 3 : la connexion a fonctionné une fois le Bureau à distance activé, le pare-feu vérifié et l'adresse IP du serveur relevée. Le test du port 3389 avant la configuration de Remmina permet de confirmer rapidement que le réseau et le pare-feu laissent passer RDP.

Les parties 2 et 4 n'ont pas été faites par manque de temps. Elles ne demandent que des manipulations simples, décrites ci-dessus.

---

## 8. Conclusion

J'ai activé le Bureau à distance sur un PC Windows 11 Professionnel, vérifié le pare-feu et l'accès au port 3389, puis pris le contrôle du PC depuis une machine virtuelle Ubuntu avec Remmina. La connexion RDP fonctionne entre les deux machines. Les parties 2 (client Windows) et 4 (RDP sous VirtualBox) restent à faire.
