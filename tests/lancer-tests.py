#!/usr/bin/env python3
"""Tests automatises SMARTTECH, a lancer depuis cli-linux.
Les tests de droits sont generes a partir de spec/matrice-droits.yaml,
recuperee sur srv a chaque execution. Aucun mot de passe n'est affiche
ni conserve (fichier temporaire 0600 supprime aussitot)."""
import os
import socket
import subprocess
import sys
import tempfile

import yaml

SRV = "srv.glsi.lan"
UTIL = "khadyja"
POINT = "/mnt/smarttech-tests"
VERS = "3.1.1"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
       f"{UTIL}@{SRV}"]

DIRECTS = {"srv.glsi.lan": "192.168.56.10",
           "pc-win.glsi.lan": "192.168.56.1",
           "cli-linux.glsi.lan": "192.168.56.50",
           "fichiers.glsi.lan": "192.168.56.10",
           "bureau.glsi.lan": "192.168.56.10"}
INVERSES = {"192.168.56.10": "srv.glsi.lan",
            "192.168.56.1": "pc-win.glsi.lan",
            "192.168.56.50": "cli-linux.glsi.lan"}
PORTS = [(SRV, 22, True), (SRV, 53, True), (SRV, 445, True),
         (SRV, 3389, True), (SRV, 6080, True),
         (SRV, 139, False), (SRV, 5902, False),
         ("pc-win.glsi.lan", 445, True)]

resultats = []


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def titre(texte):
    print(f"\n--- {texte} ---", flush=True)


def verifier(nom, ok, detail=""):
    resultats.append((nom, ok))
    etat = "OK   " if ok else "ECHEC"
    suite = f"  -> {detail}" if (detail and not ok) else ""
    print(f"[{etat}] {nom}{suite}", flush=True)


# ---------- Montage SMB ----------
def monter(partage, nom=None, mdp=None, seal=False, invite=False):
    opts = [f"vers={VERS}", f"uid={os.getuid()}", f"gid={os.getgid()}"]
    cred = None
    if invite:
        opts.append("guest")
    else:
        cred = tempfile.NamedTemporaryFile("w", delete=False)
        cred.write(f"username={nom}\npassword={mdp}\n")
        cred.close()
        opts.append(f"credentials={cred.name}")
    if seal:
        opts.append("seal")
    r = sh(["sudo", "mount", "-t", "cifs", f"//{SRV}/{partage}", POINT,
            "-o", ",".join(opts)])
    if cred:
        os.unlink(cred.name)
    return r.returncode == 0


def demonter():
    sh(["sudo", "umount", POINT])


def ecrire():
    chemin = os.path.join(POINT, f"test-auto-{os.getpid()}.txt")
    try:
        with open(chemin, "w") as f:
            f.write("test")
        os.unlink(chemin)
        return True
    except OSError:
        return False


def essayer(partage, nom=None, mdp=None, seal=False, invite=False):
    """Retourne (montage_ok, ecriture_ok), puis demonte."""
    if not monter(partage, nom, mdp, seal, invite):
        return False, False
    ecrit = ecrire()
    demonter()
    return True, ecrit


# ---------- Tests ----------
def tests_dhcp():
    titre("DHCP")
    adresses = sh(["ip", "-4", "-o", "addr", "show"]).stdout
    verifier("adresse 192.168.56.50 recue (reservation Kea)",
             "192.168.56.50/24" in adresses)
    etat = sh(["resolvectl", "status"]).stdout
    verifier("serveur DNS 192.168.56.10 distribue", "192.168.56.10" in etat)
    verifier("domaine glsi.lan distribue", "glsi.lan" in etat)


def tests_dns():
    titre("DNS")
    for nom, ip in DIRECTS.items():
        sortie = sh(["getent", "ahostsv4", nom]).stdout.split()
        verifier(f"{nom} -> {ip}", sortie[:1] == [ip], " ".join(sortie[:1]))
    for ip, nom in INVERSES.items():
        sortie = sh(["getent", "hosts", ip]).stdout.split()
        verifier(f"inverse {ip} -> {nom}", nom in sortie)


def tests_ssh():
    titre("SSH")
    r = sh(SSH + ["hostname"])
    verifier("connexion par cle vers srv",
             r.returncode == 0 and r.stdout.strip() == "srv", r.stderr.strip())
    r = sh(["ssh", "-o", "BatchMode=yes", "-o", "PubkeyAuthentication=no",
            "-o", "ConnectTimeout=5", f"{UTIL}@{SRV}", "true"])
    verifier("mot de passe refuse (cle uniquement)",
             r.returncode != 0 and "Permission denied" in r.stderr,
             r.stderr.strip())


def port_ouvert(hote, port):
    try:
        socket.create_connection((hote, port), timeout=2).close()
        return True
    except OSError:
        return False


def tests_ports():
    titre("Ports")
    for hote, port, attendu in PORTS:
        etat = "ouvert" if attendu else "ferme"
        verifier(f"{hote}:{port} {etat}", port_ouvert(hote, port) == attendu)


def niveau(utilisateur, partage):
    rang = {"lecture": 1, "ecriture": 2}
    return max([rang.get(partage["acces"].get(g), 0)
                for g in utilisateur["groupes"]] + [0])


def tests_droits(spec, mdp):
    titre("Droits (generes depuis matrice-droits.yaml)")
    noms = [u["nom"] for u in spec["utilisateurs"]]
    for u in spec["utilisateurs"]:
        nom = u["nom"]
        if nom not in mdp:
            verifier(f"mot de passe de {nom} disponible", False,
                     "relancer appliquer-matrice.py sur srv")
            continue
        for p, d in spec["partages"].items():
            if p == "homes":
                monte, ecrit = essayer("homes", nom, mdp[nom])
                verifier(f"{nom} : son dossier personnel en ecriture",
                         monte and ecrit)
                for autre in noms:
                    if autre != nom:
                        monte, _ = essayer(autre, nom, mdp[nom])
                        verifier(f"{nom} : dossier de {autre} refuse",
                                 not monte)
                continue
            n = niveau(u, d)
            seal = d.get("chiffrement") == "obligatoire"
            monte, ecrit = essayer(p, nom, mdp[nom], seal=seal)
            attendu = ["refuse", "lecture seule", "ecriture"][n]
            ok = (monte, ecrit) == [(False, False), (True, False),
                                    (True, True)][n]
            verifier(f"{nom} sur {p} : {attendu}", ok,
                     f"montage={monte} ecriture={ecrit}")


def tests_invite(spec):
    titre("Acces invite")
    for p in spec["partages"]:
        monte, _ = essayer(p, invite=True)
        verifier(f"invite refuse sur {p}", not monte)


def lignes_partage(partage):
    sortie = sh(SSH + ["sudo", "-n", "/usr/bin/smbstatus", "-S"]).stdout
    return [l.split()[-2] for l in sortie.splitlines() if l.split()[:1] == [partage] and len(l.split()) >= 3]


def tests_chiffrement(spec, mdp):
    titre("Chiffrement")
    for p, d in spec["partages"].items():
        if p == "homes":
            continue
        exige = d.get("chiffrement") == "obligatoire"
        for u in spec["utilisateurs"]:
            if u["nom"] in mdp and niveau(u, d) > 0:
                if monter(p, u["nom"], mdp[u["nom"]], seal=exige):
                    lignes = lignes_partage(p)
                    demonter()
                    chiffre = bool(lignes) and all("AES" in l for l in lignes)
                    clair = bool(lignes) and not any("AES" in l
                                                     for l in lignes)
                    etat = "chiffre" if exige else "non chiffre"
                    verifier(f"{p} : {etat}", chiffre if exige else clair)
                else:
                    verifier(f"{p} : montage pour test de chiffrement", False)
                break


def lire_mots_de_passe():
    r = sh(SSH + ["sudo", "-n", "/usr/bin/cat",
                  "/etc/smarttech/mots-de-passe"])
    if r.returncode != 0:
        sys.exit("Lecture des mots de passe impossible : " + r.stderr)
    return dict(l.split(":", 1) for l in r.stdout.splitlines() if ":" in l)


def main():
    print("Mot de passe sudo de khadyja (demande une seule fois) :")
    if subprocess.run(["sudo", "-v"]).returncode != 0:
        sys.exit("sudo indisponible")
    sh(["sudo", "mkdir", "-p", POINT])
    demonter()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".yaml")
    tmp.close()
    r = sh(["scp", "-q", "-o", "BatchMode=yes",
            f"{UTIL}@{SRV}:smarttech/spec/matrice-droits.yaml", tmp.name])
    if r.returncode != 0:
        sys.exit("Matrice introuvable sur srv : " + r.stderr)
    with open(tmp.name) as f:
        spec = yaml.safe_load(f)
    os.unlink(tmp.name)
    mdp = lire_mots_de_passe()

    tests_dhcp()
    tests_dns()
    tests_ssh()
    tests_ports()
    tests_droits(spec, mdp)
    tests_invite(spec)
    tests_chiffrement(spec, mdp)

    total = len(resultats)
    reussis = sum(1 for _, ok in resultats if ok)
    print(f"\n=== {reussis}/{total} tests reussis ===")
    sys.exit(0 if reussis == total else 1)


if __name__ == "__main__":
    main()
