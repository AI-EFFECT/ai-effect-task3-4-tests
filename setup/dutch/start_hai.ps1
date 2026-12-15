# Builds and starts the Dutch HAI stack from ~/dutch-wp3-hai (paulban/ai-effect-wp3 22fbb6e, files unchanged):
# simulator image from InteractiveAI feat/wp3-simulator-config-api, then the HAI compose (proxy on 8443).
# The InteractiveAI CAB platform is not started.
$ErrorActionPreference = "Continue"
function RandHex($n) { -join ((1..$n) | ForEach-Object { '{0:x}' -f (Get-Random -Maximum 16) }) }
# Fork checkout with submodules: set $env:NL_HAI_REPO, else ~/dutch-wp3-hai
$repo = if ($env:NL_HAI_REPO) { $env:NL_HAI_REPO } else { "$HOME\dutch-wp3-hai" }
$uc  = "$repo\use-cases\dutch-node-hai-testing"
$sim = "$uc\services\human_ai_interaction_testing\InteractiveAI\usecases_examples\PowerGrid"
docker network create ai-effect-services 2>$null | Out-Null
"building the simulator image (powergrid-simulator-app), several minutes the first time"
docker build -f "$sim\Dockerfile.app" -t powergrid-simulator-app:latest $sim
$env:HAI_SESSION_TOKEN_SECRET = RandHex 64
$env:HAI_PUBLIC_BASE_URL = "http://localhost:8443"
$env:SERVICE_API_KEY = RandHex 64
docker compose -f "$uc\docker-compose.yml" up -d --build
for ($i = 0; $i -lt 60; $i++) {
    try { if ((Invoke-WebRequest -UseBasicParsing http://localhost:8443/svc/hai/health).StatusCode -eq 200) { "HAI service healthy"; break } } catch {}
    Start-Sleep 5
}
docker ps --filter "name=hai-" --format "table {{.Names}}\t{{.Status}}"
