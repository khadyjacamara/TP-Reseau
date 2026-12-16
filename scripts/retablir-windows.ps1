#Requires -RunAsAdministrator
# Remet PC-WIN dans son etat d'origine (a lancer en fin de TP).
$ErrorActionPreference = "Continue"
function Etat($signe, $texte) { Write-Host "[$signe] $texte" }

$rep = Read-Host "Supprimer partage, regles, utilisateur dg, groupe direction et C:\Partages ? (o/n)"
if ($rep -ne "o") { Write-Host "Annule."; exit }

if (Get-SmbShare -Name "Direction" -ErrorAction SilentlyContinue) { Remove-SmbShare -Name "Direction" -Force; Etat "-" "partage Direction supprime" }
$regle = "SMB Direction (reseau hote uniquement)"
if (Get-NetFirewallRule -DisplayName $regle -ErrorAction SilentlyContinue) { Remove-NetFirewallRule -DisplayName $regle; Etat "-" "regle pare-feu supprimee" }
Get-DnsClientNrptRule | Where-Object { $_.Namespace -contains ".glsi.lan" } | ForEach-Object { Remove-DnsClientNrptRule -Name $_.Name -Force; Etat "-" "regle NRPT supprimee" }
if (Get-LocalUser -Name "dg" -ErrorAction SilentlyContinue) { Remove-LocalUser -Name "dg"; Etat "-" "utilisateur dg supprime" }
if (Get-LocalGroup -Name "direction" -ErrorAction SilentlyContinue) { Remove-LocalGroup -Name "direction"; Etat "-" "groupe direction supprime" }
if (Test-Path "C:\Partages") { Remove-Item "C:\Partages" -Recurse -Force; Etat "-" "dossier C:\Partages supprime" }
Clear-DnsClientCache
Write-Host "Windows remis en etat (SMBv1 reste desactive, c'est le reglage par defaut)."
