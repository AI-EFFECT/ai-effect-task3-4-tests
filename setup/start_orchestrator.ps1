# Starts the WP3 orchestrator (week3/parameters copy) and connects the German service to it.
# German node: start dpp-t34 first, so this script can connect it to the network.
$ErrorActionPreference = "Continue"
# Orchestrator folder: set $env:WP3_ORCHESTRATOR to <ai-effect-wp3>\orchestrator, else the folder next to this script.
$orch = if ($env:WP3_ORCHESTRATOR) { $env:WP3_ORCHESTRATOR } else { Join-Path $PSScriptRoot "orchestrator" }
function RandHex($n) { -join ((1..$n) | ForEach-Object { '{0:x}' -f (Get-Random -Maximum 16) }) }
docker network create ai-effect-services 2>$null | Out-Null
$envFile = Join-Path $orch ".env"
if (-not (Test-Path $envFile)) {
    "REDIS_PASSWORD=$(RandHex 32)`nORCHESTRATOR_API_KEY=$(RandHex 48)" | Set-Content -Encoding ascii $envFile
    "created .env in the orchestrator folder with new random values"
}
docker compose -f (Join-Path $orch "docker-compose.yml") up -d --build
docker network connect ai-effect-services dpp-t34 2>$null
for ($i = 0; $i -lt 30; $i++) {
    try { if ((Invoke-WebRequest -UseBasicParsing http://127.0.0.1:18000/health).StatusCode -eq 200) { "orchestrator healthy"; break } } catch {}
    Start-Sleep 2
}
docker ps --format "table {{.Names}}\t{{.Status}}"
