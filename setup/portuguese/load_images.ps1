# Unpacks the TEF delivery (613d884) and loads its six images into Docker. Run once.
# Usage:  .\load_images.ps1 -Zip "$HOME\Downloads\tef-delivery-613d884.zip" -Dest C:\T34
param(
    [Parameter(Mandatory = $true)][string]$Zip,
    [string]$Dest = "C:\T34"
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force $Dest | Out-Null
"unpacking $Zip into $Dest (2.3 GB, a few minutes)"
tar -xf $Zip -C $Dest --exclude "__MACOSX*"
$dir = Join-Path $Dest "tef-delivery-613d884"

"checking file checksums against VERSIONS.txt"
$lines = Get-Content (Join-Path $dir "VERSIONS.txt")
$start = [array]::IndexOf($lines, ($lines | Where-Object { $_ -like "File checksums*" } | Select-Object -First 1))
$bad = 0
foreach ($l in $lines[($start + 1)..($lines.Count - 1)]) {
    if ($l -notmatch "^([0-9a-f]{64})\s+(\S+)$") { continue }
    $f = Join-Path $dir $Matches[2]
    $ok = (Get-FileHash $f -Algorithm SHA256).Hash.ToLower() -eq $Matches[1]
    "  $($Matches[2]): $(if ($ok) { 'ok' } else { 'MISMATCH' })"
    if (-not $ok) { $bad++ }
}
if ($bad) { throw "$bad file(s) did not match VERSIONS.txt; download the delivery again" }

Get-ChildItem $dir -Filter *.tar.gz | ForEach-Object { "loading $($_.Name)"; docker load -i $_.FullName }
"done. delivery_dir for t34-settings.json: $($dir -replace '\\', '/')"
