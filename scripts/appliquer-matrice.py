#!/usr/bin/env python3
"""Applique spec/matrice-droits.yaml sur srv : groupes, utilisateurs,
comptes Samba et dossiers. Relancable sans erreur ni doublon."""
import grp
import os
import pwd
import secrets
import subprocess
import sys

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(RACINE, "spec", "matrice-droits.yaml")
SECRETS = "/etc/smarttech/mots-de-passe"  # hors depot Git, root seul


def run(*cmd, entree=None):
    subprocess.run(cmd, check=True, text=True, input=entree,
                   stdout=subprocess.DEVNULL)


def groupe_existe(nom):
    try:
        grp.getgrnam(nom)
        return True
    except KeyError:
        return False


def utilisateur_existe(nom):
    try:
        pwd.getpwnam(nom)
        return True
    except KeyError:
        return False


def lire_secrets():
    mdp = {}
    if os.path.exists(SECRETS):
        with open(SECRETS) as f:
            for ligne in f:
                if ":" in ligne:
                    nom, valeur = ligne.rstrip("\n").split(":", 1)
                    mdp[nom] = valeur
    return mdp


def ecrire_secrets(mdp):
    os.makedirs(os.path.dirname(SECRETS), mode=0o700, exist_ok=True)
    fd = os.open(SECRETS, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        for nom, valeur in mdp.items():
            f.write(f"{nom}:{valeur}\n")


def compte_samba_existe(nom):
    sortie = subprocess.run(["pdbedit", "-L"], capture_output=True,
                            text=True).stdout
    return any(l.split(":")[0] == nom for l in sortie.splitlines())


def main():
    if os.geteuid() != 0:
        sys.exit("Lancer avec sudo.")
    with open(SPEC) as f:
        spec = yaml.safe_load(f)
    mdp = lire_secrets()

    # 1. Groupes
    for g in spec["groupes"]:
        if groupe_existe(g):
            print(f"[=] groupe deja present : {g}")
        else:
            run("groupadd", g)
            print(f"[+] groupe cree : {g}")

    # 2. Utilisateurs Linux et comptes Samba
    for u in spec["utilisateurs"]:
        nom = u["nom"]
        if utilisateur_existe(nom):
            print(f"[=] utilisateur deja present : {nom}")
        else:
            run("useradd", "-m", "-s", "/bin/bash", nom)
            print(f"[+] utilisateur cree : {nom}")
        run("usermod", "-G", ",".join(u["groupes"]), nom)
        os.chmod(f"/home/{nom}", 0o700)
        if nom not in mdp:
            mdp[nom] = secrets.token_urlsafe(12)
            ecrire_secrets(mdp)
        if compte_samba_existe(nom):
            print(f"[=] compte Samba deja present : {nom}")
        else:
            run("smbpasswd", "-a", "-s", nom,
                entree=f"{mdp[nom]}\n{mdp[nom]}\n")
            print(f"[+] compte Samba cree : {nom}")

    # 3. Dossiers des partages (homes est cree avec useradd -m)
    for nom_p, p in spec["partages"].items():
        if nom_p == "homes":
            continue
        chemin = p["chemin"]
        ecriture = [g for g, d in p["acces"].items() if d == "ecriture"]
        lecture = [g for g, d in p["acces"].items() if d == "lecture"]
        if not ecriture:
            sys.exit(f"Partage {nom_p} : aucun groupe en ecriture")
        os.makedirs(chemin, exist_ok=True)
        run("chown", f"root:{ecriture[0]}", chemin)
        run("chmod", "2770", chemin)
        for g in lecture:
            run("setfacl", "-m", f"g:{g}:rx", chemin)
            run("setfacl", "-d", "-m", f"g:{g}:rx", chemin)
        print(f"[=] dossier pret : {chemin}")

    print("Matrice appliquee.")


if __name__ == "__main__":
    main()
