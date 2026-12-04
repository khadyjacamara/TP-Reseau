# TP : Mise en place du protocole SSH

**Cours :** Services réseaux avancés
**Établissement :** DGI-ESP / UCAD, L3 GLSI
**Auteures :** Khadyja Camara, Nafissatou Lo

---

## 1. Introduction

Ce rapport décrit la configuration d'un accès SSH sécurisé entre deux machines virtuelles Ubuntu. L'objectif est d'établir une connexion chiffrée **sans mot de passe**, grâce à l'authentification par clés cryptographiques.

Les deux machines ne sont pas sur le même réseau local. Elles ont donc été interconnectées grâce à un VPN, **ZeroTier**, qui crée un réseau privé virtuel entre les machines qui le rejoignent.

## 2. Architecture client-serveur

| Rôle | Machine | Utilisateur | Adresse ZeroTier |
|------|---------|-------------|------------------|
| Client | `dyjub` | `khadyja` | `10.191.196.26` |
| Serveur SSH | `martin-matin` | `martin-matin` | `10.191.196.180` |

Le client initie la connexion. Le serveur écoute sur le port 22 (port par défaut de SSH).

## 3. Mise en place du VPN ZeroTier

Sur chaque machine, nous avons installé `curl` puis ZeroTier :

```bash
sudo apt install curl
curl -s https://install.zerotier.com | sudo bash
```

Nous avons vérifié que le service tourne :

```bash
sudo systemctl status zerotier-one
```

Puis nous avons rejoint le même réseau ZeroTier :

```bash
sudo zerotier-cli join 743993800fa136c3
```

La commande renvoie `200 join OK`. Le réseau est ensuite visible avec :

```bash
sudo zerotier-cli listnetworks
```


Chaque machine reçoit alors une adresse sur l'interface ZeroTier. Nous l'avons relevée avec :

```bash
ip a
```


## 4. Installation du serveur SSH

Sur le serveur, nous avons installé OpenSSH :

```bash
sudo apt update && sudo apt install openssh-server -y
```

Nous avons vérifié que le service est actif :

```bash
sudo systemctl status ssh
```

Le service doit afficher `active (running)` et écouter sur le port 22.

![Service SSH actif sur le serveur](images/03-ssh-status-serveur.jpg)

## 5. Test de connectivité

Depuis le serveur vers le client :

```bash
ping 10.191.196.26
```

Depuis le client vers le serveur :

```bash
ping 10.191.196.180
```

Les deux machines se joignent à travers ZeroTier.


## 6. Première connexion SSH (avec mot de passe)

Depuis le client, nous avons essayé une première connexion :

```bash
ssh martin-matin@10.191.196.180
```

Au premier essai, SSH demande de confirmer l'authenticité du serveur (`yes`) puis le mot de passe du compte. Un premier mot de passe saisi a été refusé (`Permission denied, please try again`), le second a été accepté. Cela confirme que la connexion fonctionne, mais qu'elle demande encore un mot de passe.

![Première connexion avec mot de passe](images/05-premiere-connexion.jpg)

## 7. Génération et copie de la clé SSH

L'authentification par clé se prépare **sur le client** : c'est lui qui possède la clé privée, et le serveur reçoit seulement la clé publique.

### 7.1 Génération de la paire de clés (sur le client)

```bash
ssh-keygen -t ed25519
```

Nous avons accepté le nom de fichier par défaut (`~/.ssh/id_ed25519`) et n'avons pas défini de passphrase. La clé publique est enregistrée dans `~/.ssh/id_ed25519.pub`.

![Génération de la clé sur le client](images/06-ssh-keygen.jpg)

### 7.2 Copie de la clé publique vers le serveur

```bash
ssh-copy-id martin-matin@10.191.196.180
```

Le mot de passe du serveur est demandé une dernière fois. Le message `Number of key(s) added: 1` confirme que la clé publique est installée dans `~/.ssh/authorized_keys` du serveur.

![Copie de la clé publique](images/07-ssh-copy-id.jpg)

## 8. Connexion sans mot de passe

Nous avons testé à nouveau la connexion :

```bash
ssh martin-matin@10.191.196.180
```

La connexion s'est établie directement, sans mot de passe : l'invite est passée de `khadyja@dyjub` à `martin-matin@martin-matin`.

![Connexion sans mot de passe](images/08-connexion-sans-mot-de-passe.jpg)

## 9. Conclusion

La configuration a été réalisée avec succès. Un accès SSH sécurisé, par clé et sans mot de passe, est opérationnel entre nos deux machines virtuelles, interconnectées par le VPN ZeroTier.
