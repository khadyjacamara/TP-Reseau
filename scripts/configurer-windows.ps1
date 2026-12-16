#Requires -RunAsAdministrator
# Configure le partage Direction sur PC-WIN. Relancable sans erreur.
# Aucun mot de passe dans ce fichier : il est demande a la saisie.
$ErrorActionPreference = "Stop"
$Dossier = "C:\Partages\Direction"
$Reseau  = "192.168.56.0/24"
function Etat($signe, $texte) { Write-Host "[$signe] $texte" }

# 1. Groupe et utilisateur
if (Get-LocalGroup -Name "direction" -ErrorAction SilentlyContinue) { Etat "=" "groupe direction deja present" }
else { New-LocalGroup -Name "direction" -Description "Direction SMARTTECH" | Out-Null; Etat "+" "groupe direction cree" }

if (Get-LocalUser -Name "dg" -ErrorAction SilentlyContinue) { Etat "=" "utilisateur dg deja present" }
else {
    $mdp = Read-Host "Mot de passe a definir pour dg" -AsSecureString
    New-LocalUser -Name "dg" -Password $mdp -PasswordNeverExpires -Description "Directeur general" | Out-Null
    Etat "+" "utilisateur dg cree"
}
$membres = Get-LocalGroupMember -Group "direction" -ErrorAction SilentlyContinue | ForEach-Object { $_.Name.Split("\")[-1] }
if ($membres -contains "dg") { Etat "=" "dg deja membre de direction" }
else { Add-LocalGroupMember -Group "direction" -Member "dg"; Etat "+" "dg ajoute a direction" }

# 2. Dossier et droits NTFS (SID : independant de la langue de Windows)
if (Test-Path $Dossier) { Etat "=" "dossier $Dossier deja present" }
else { New-Item -ItemType Directory -Path $Dossier -Force | Out-Null; Etat "+" "dossier $Dossier cree" }
icacls $Dossier /inheritance:r | Out-Null
icacls $Dossier /grant "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" "direction:(OI)(CI)M" | Out-Null
Etat "=" "droits NTFS appliques (Administrateurs, SYSTEM, direction)"

# 3. SMBv1 desactive
if ((Get-SmbServerConfiguration).EnableSMB1Protocol) { Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force; Etat "+" "SMBv1 desactive" }
else { Etat "=" "SMBv1 deja desactive" }

# 4. Partage SMB
if (Get-SmbShare -Name "Direction" -ErrorAction SilentlyContinue) { Etat "=" "partage Direction deja present" }
else { New-SmbShare -Name "Direction" -Path $Dossier -FullAccess "direction" -Description "Partage Direction SMARTTECH" | Out-Null; Etat "+" "partage Direction cree" }

# 5. Pare-feu : SMB uniquement depuis le reseau hote uniquement
$regle = "SMB Direction (reseau hote uniquement)"
if (Get-NetFirewallRule -DisplayName $regle -ErrorAction SilentlyContinue) { Etat "=" "regle pare-feu deja presente" }
else { New-NetFirewallRule -DisplayName $regle -Direction Inbound -Protocol TCP -LocalPort 445 -RemoteAddress $Reseau -Action Allow | Out-Null; Etat "+" "regle pare-feu creee" }

# 6. Resolution de glsi.lan (regle NRPT ciblee)
if (Get-DnsClientNrptRule | Where-Object { $_.Namespace -contains ".glsi.lan" }) { Etat "=" "regle NRPT deja presente" }
else { Add-DnsClientNrptRule -Namespace ".glsi.lan" -NameServers "192.168.56.10"; Etat "+" "regle NRPT creee" }

Write-Host "Windows configure."
