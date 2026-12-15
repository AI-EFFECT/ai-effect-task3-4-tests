# Builds and starts the Danish services from ai-effect-wp3 main b12cf2f (files unchanged). The
# orchestrator is started through ..\start_orchestrator.ps1. The web UI is not needed for T3.4 and is not started.
$ErrorActionPreference = "Continue"
docker network create ai-effect-services 2>$null | Out-Null
& (Join-Path $PSScriptRoot "..\start_orchestrator.ps1")
# Danish use case folder: set $env:DK_USE_CASE to <ai-effect-wp3 at b12cf2f>\use-cases\denmark-node
$uc = if ($env:DK_USE_CASE) { $env:DK_USE_CASE } else { Join-Path $PSScriptRoot "ai-effect-wp3-main\use-cases\denmark-node" }
docker compose -f "$uc\docker-compose.yml" up -d --build config-assistant ollama topology-generator draw-topology
docker exec dk-ollama ollama show qwen2.5:1.5b 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { "downloading the Ollama model qwen2.5:1.5b (only used with --prompt)"; docker exec dk-ollama ollama pull qwen2.5:1.5b }
Start-Sleep 5
foreach ($p in 18101, 18102, 18103) {
    try { "port $p health: " + (Invoke-WebRequest -UseBasicParsing "http://localhost:$p/health").Content } catch { "port $p health: not answering yet" }
}
