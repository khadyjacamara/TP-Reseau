# TP DNS : installation et configuration d'un serveur BIND9

- **Auteure** : Khadyja Camara
- **Classe** : L3GLSI-C
- **Matière** : Services Réseaux Avancés (DGI/ESP-UCAD 2026-2027)
- **Enseignant** : Dr Keba GUEYE
- **Date** : 13 décembre 2026
- **Environnement** : VM Ubuntu (dyjub) sous VirtualBox, BIND9, domaine glsi.local

## Objectif

Mettre en place un serveur DNS autoritaire avec BIND9 pour le domaine local glsi.local : zone directe, zone inverse, alias (CNAME), serveur de messagerie (MX), puis valider le fonctionnement avec dig, en observant le rôle du cache et du flag aa.

## Plan d'adressage

| Nom | Adresse | Rôle |
|---|---|---|
| ns1.glsi.local | 192.168.100.1 | Serveur DNS (cette VM) |
| www.glsi.local | 192.168.100.10 | Serveur web |
| mail.glsi.local | 192.168.100.20 | Serveur de messagerie |
| client1.glsi.local | 192.168.100.30 | Poste client |
| web.glsi.local | alias de www | CNAME |

## 1. Identifier l'adresse IP du serveur

Avant de configurer le DNS, on repère l'adresse IP de la VM sur le réseau local. Le serveur DNS utilisera l'adresse de l'interface enp0s8.

```bash
ip -br a
```

![Adresses IP de la VM](images/01_ip.png)

*Adresses IP de la VM*

**Interprétation :** L'interface enp0s8 porte 192.168.100.1/24 : c'est l'adresse du serveur DNS. Toutes les configurations (listen-on, enregistrement A de ns1, resolv.conf) utilisent donc le réseau 192.168.100.0/24.

## 2. Déclarer le serveur dans /etc/hosts

On ajoute une ligne associant l'adresse du serveur à son nom, pour que la machine puisse se résoudre elle-même avant que BIND ne fonctionne.

```bash
sudo nano /etc/hosts
cat /etc/hosts
```

![Fichier /etc/hosts](images/02_hosts.png)

*Fichier /etc/hosts*

**Interprétation :** La dernière ligne (192.168.100.1 ns1.glsi.local ns1) fait la correspondance locale nom / adresse sans passer par le DNS.

## 3. Installer BIND9 et vérifier le service

Installation des paquets bind9, bind9utils et bind9-doc, puis contrôle de l'état du service named.

```bash
sudo apt update
sudo apt install bind9 bind9utils bind9-doc -y
systemctl status named
```

![État du service named après installation](images/03_status_named.png)

*État du service named après installation*

**Interprétation :** Le service est active (running) et enabled : il démarre automatiquement au boot. Le message resolver priming query complete: timed out est sans gravité à ce stade, BIND n'avait pas encore de configuration de forwarders.

## 4. Vérifier l'écoute sur le port 53

On contrôle que named écoute bien sur l'adresse du serveur.

```bash
sudo ss -tulnp | grep 192.168.100.1
```

![Sockets ouverts sur 192.168.100.1](images/04_port53.png)

*Sockets ouverts sur 192.168.100.1*

**Interprétation :** named écoute en UDP et en TCP sur 192.168.100.1:53 (UDP pour les requêtes courantes, TCP pour les réponses volumineuses et les transferts de zone). Les lignes zerotier-one correspondent à un autre service sur d'autres ports et n'ont pas de rapport avec le DNS.

## 5. Configurer named.conf.options

On sauvegarde le fichier d'origine puis on le remplace par la configuration suivante.

```bash
sudo cp /etc/bind/named.conf.options /etc/bind/named.conf.options.old
sudo nano /etc/bind/named.conf.options
```

![Fichier named.conf.options](images/05_named_conf_options.png)

*Fichier named.conf.options*

**Interprétation :** listen-on limite l'écoute à localhost et à 192.168.100.1. allow-query et allow-recursion restreignent le service au réseau local : sans cela, le serveur deviendrait un résolveur ouvert, exploitable pour des attaques par amplification. forwarders (8.8.8.8 et 1.1.1.1) envoie les requêtes externes à des résolveurs publics. dnssec-validation auto active la validation DNSSEC.

## 6. Vérifier la syntaxe de la configuration

named-checkconf contrôle les fichiers de configuration avant tout redémarrage.

```bash
sudo named-checkconf
```

![named-checkconf sans erreur](images/06_named_checkconf.png)

*named-checkconf sans erreur*

**Interprétation :** Aucun message n'est affiché : la configuration est syntaxiquement correcte.

## 7. Déclarer les zones dans named.conf.local

On crée le dossier des zones puis on déclare la zone directe et la zone inverse.

```bash
sudo mkdir -p /etc/bind/zones
sudo nano /etc/bind/named.conf.local
```

![Fichier named.conf.local](images/07_named_conf_local.png)

*Fichier named.conf.local*

**Interprétation :** La zone glsi.local est de type master (copie de référence). La zone inverse s'appelle 100.168.192.in-addr.arpa : les octets du réseau 192.168.100 sont écrits à l'envers.

## 8. Créer la zone directe db.glsi

Le fichier de zone associe les noms aux adresses IP : enregistrement SOA, NS, A, CNAME et MX.

```bash
sudo nano /etc/bind/zones/db.glsi
```

![Fichier /etc/bind/zones/db.glsi](images/08_db_glsi.png)

*Fichier /etc/bind/zones/db.glsi*

**Interprétation :** Le SOA désigne ns1.glsi.local. comme serveur primaire et khadyja.glsi.local. comme contact (khadyja@glsi.local). Le numéro de série 2026121303 suit le format AAAAMMJJnn et doit être incrémenté à chaque modification. Les noms complets se terminent par un point (nom absolu), sinon BIND ajoute l'origine de la zone. Web est un alias (CNAME) de www, et le MX pointe vers mail.glsi.local avec la priorité 10.

## 9. Créer la zone inverse db.inv

Le fichier de zone inverse contient les enregistrements PTR (adresse vers nom).

```bash
sudo nano /etc/bind/zones/db.inv
```

![Fichier /etc/bind/zones/db.inv](images/09_db_inv.png)

*Fichier /etc/bind/zones/db.inv*

**Interprétation :** Dans une zone inverse, seul le dernier octet est indiqué (1, 10, 20, 30) : le reste de l'adresse est fourni par le nom de la zone. Chaque PTR renvoie un nom complet terminé par un point.

## 10. Vérifier les zones avec named-checkzone

Chaque zone est contrôlée individuellement avant le redémarrage.

```bash
sudo named-checkzone glsi.local /etc/bind/zones/db.glsi
sudo named-checkzone 100.168.192.in-addr.arpa /etc/bind/zones/db.inv
```

![named-checkzone : OK pour les deux zones](images/10_checkzone_ok.png)

*named-checkzone : OK pour les deux zones*

**Interprétation :** Les deux zones sont chargées avec le serial 2026121303 et renvoient OK : la syntaxe est correcte.

## 11. Provoquer volontairement une erreur

On travaille sur une copie temporaire pour ne pas abîmer la vraie zone : on retire le point final de ns1.glsi.local. et on relance la vérification.

```bash
cp /etc/bind/zones/db.glsi /tmp/db.test
sed -i 's/ns1.glsi.local\./ns1.glsi.local/' /tmp/db.test
named-checkzone glsi.local /tmp/db.test
rm /tmp/db.test
```

![Erreur causée par l'oubli du point final](images/11_erreur_volontaire.png)

*Erreur causée par l'oubli du point final*

**Interprétation :** BIND signale que NS 'ns1.glsi.local.glsi.local' n'a pas d'enregistrement d'adresse, et la zone n'est pas chargée. Sans le point final, BIND considère le nom comme relatif et lui ajoute l'origine de la zone, d'où le doublon glsi.local.glsi.local. C'est l'erreur classique à éviter.

## 12. Redémarrer named et contrôler son état

Une fois les zones validées, on applique la configuration.

```bash
sudo systemctl restart named
systemctl status named
```

![named actif après redémarrage](images/12_status_apres_restart.png)

*named actif après redémarrage*

**Interprétation :** Le service est de nouveau active (running) avec la nouvelle configuration.

## 13. Consulter les journaux

Les logs confirment le chargement des zones.

```bash
sudo journalctl -u named -n 20
```

![Journal du service named](images/13_journalctl.png)

*Journal du service named*

**Interprétation :** Les lignes zone glsi.local/IN: loaded serial 2026121303 et zone 100.168.192.in-addr.arpa/IN: loaded serial 2026121303, suivies de all zones loaded, prouvent que BIND sert bien nos deux zones.

## 14. Configurer le client (resolv.conf)

Le résolveur de la machine est pointé vers notre serveur DNS.

```bash
sudo nano /etc/resolv.conf
cat /etc/resolv.conf
```

![Fichier /etc/resolv.conf](images/14_resolv_conf.png)

*Fichier /etc/resolv.conf*

**Interprétation :** nameserver 192.168.100.1 indique le serveur à interroger. search glsi.local permet d'écrire www au lieu de www.glsi.local.

## 15. Test de la zone directe : enregistrement A

Résolution du nom www.glsi.local.

```bash
dig www.glsi.local
```

![dig www.glsi.local](images/15_dig_www.png)

*dig www.glsi.local*

**Interprétation :** status: NOERROR : la requête a abouti. Le flag aa (authoritative answer) indique que la réponse vient directement de notre serveur, qui fait autorité pour glsi.local. La réponse est 192.168.100.10, avec un TTL de 604800 s (7 jours) hérité de $TTL. Le warning sur .local et mDNS est normal, ce suffixe est réservé au multicast DNS.

## 16. Test de l'alias : enregistrement CNAME

Résolution de web.glsi.local, qui est un alias de www.

```bash
dig web.glsi.local
```

![dig web.glsi.local](images/16_dig_web_cname.png)

*dig web.glsi.local*

**Interprétation :** La section Answer contient deux lignes : le CNAME web vers www.glsi.local., puis le A de www.glsi.local. (192.168.100.10). Le serveur suit lui-même l'alias et renvoie l'adresse finale.

## 17. Test du serveur de messagerie : enregistrement MX

Recherche du serveur de messagerie du domaine.

```bash
dig MX glsi.local
```

![dig MX glsi.local](images/17_dig_mx.png)

*dig MX glsi.local*

**Interprétation :** La réponse indique 10 mail.glsi.local. (priorité 10). La section Additional donne déjà l'adresse 192.168.100.20 de mail : le client économise une requête.

## 18. Test de résolution externe, 1re requête

Résolution d'un nom hors de notre zone, via les forwarders.

```bash
dig google.com
```

![dig google.com (1re fois)](images/18_dig_google_1.png)

*dig google.com (1re fois)*

**Interprétation :** Le flag aa est absent : notre serveur ne fait pas autorité pour google.com, il a relayé la requête aux forwarders. Le Query time est de 15 msec (temps d'un aller-retour sur Internet). Le TTL vaut 294 s. Cela confirme aussi que la VM a accès à Internet.

## 19. Test de résolution externe, 2e requête (effet du cache)

La même commande est relancée juste après.

```bash
dig google.com
```

![dig google.com (2e fois)](images/19_dig_google_2.png)

*dig google.com (2e fois)*

**Interprétation :** Le Query time tombe à 1 msec : la réponse vient du cache de notre serveur. Le TTL est passé de 294 s à 215 s, soit les secondes écoulées entre les deux requêtes : le TTL décroît dans le cache jusqu'à expiration.

## 20. Test de la résolution inverse : enregistrement PTR

Recherche du nom associé à l'adresse 192.168.100.10.

```bash
dig -x 192.168.100.10
```

![dig -x 192.168.100.10](images/20_dig_ptr.png)

*dig -x 192.168.100.10*

**Interprétation :** dig interroge 10.100.168.192.in-addr.arpa et obtient le PTR www.glsi.local. Le flag aa est présent : la réponse vient de notre zone inverse. La résolution inverse est utilisée notamment par les serveurs de messagerie pour vérifier la cohérence adresse / nom.

## Conclusion

Ce TP a permis de mettre en place un serveur DNS BIND9 complet : résolution directe (A, CNAME, MX), résolution inverse (PTR), résolution externe par forwarders et mise en cache. Les tests dig ont montré la différence entre une réponse faisant autorité (flag aa) et une réponse relayée, ainsi que l'effet du cache sur le temps de réponse. Deux règles sont à retenir : terminer les noms complets par un point et incrémenter le numéro de série à chaque modification de la zone.
