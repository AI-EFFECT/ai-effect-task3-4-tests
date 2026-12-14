# Unpack the San Severo overvoltage data (confidential, Enel) into $HOME\T33\data.
# Usage:  .\setup_data.ps1 -Zip "$HOME\Downloads\OneDrive_1_07-12-2026.zip"
param([Parameter(Mandatory = $true)][string]$Zip)
$ErrorActionPreference = "Stop"
$root = "$HOME\T33\data\overvoltages_dec"
$monthly = "$root\monthly_grid_models"
$grid = "$root\ppnet_DW00.1.385218-BI_202412"
$tmp = "$HOME\ov-tmp"
New-Item -ItemType Directory -Force $monthly, $grid, $tmp | Out-Null
tar -xf $Zip -C $tmp
Get-ChildItem $tmp -Recurse -Filter *.zip | ForEach-Object { tar -xf $_.FullName -C $tmp }
Get-ChildItem $tmp -Recurse -Filter "ppnet_*.json" | Move-Item -Destination $grid -Force
Get-ChildItem $tmp -Recurse -Filter "*.json" | Move-Item -Destination $monthly -Force
if (Test-Path "$monthly\DW00.1.385218-BI.json") { Rename-Item "$monthly\DW00.1.385218-BI.json" "DW00.1.385218-BI_202407.json" }
Remove-Item -Recurse -Force $tmp
$n = (Get-ChildItem $monthly -Filter *.json).Count
"monthly models: $n (need 12)"
"grid file: $((Get-ChildItem $grid -Filter *.json).Name)"
