# Builds and starts the Dutch synthesizer and benchmark (Dutch node fork paulban/ai-effect-wp3 at 22fbb6e, files unchanged)
# with a T3.4-only port override so they can be measured directly.
$ErrorActionPreference = "Continue"
$env:NODE_PUBLIC_BASE_URL = "http://localhost"
docker network create ai-effect-services 2>$null | Out-Null
# Dutch use-cases folder: set $env:NL_USE_CASES to <paulban/ai-effect-wp3 at 22fbb6e>\use-cases
$uc = if ($env:NL_USE_CASES) { $env:NL_USE_CASES } else { Join-Path $PSScriptRoot "use-cases" }
$t = $PSScriptRoot
docker compose -f "$uc\dutch-node-data-synthesizer\docker-compose.yml" -f "$t\ports-synthesizer.yml" up -d --build
docker compose -f "$uc\dutch-node-benchmarking\docker-compose.yml" -f "$t\ports-benchmark.yml" up -d --build
Start-Sleep 10
foreach ($p in 18411, 18412) {
    try { "port $p health: " + (Invoke-WebRequest -UseBasicParsing "http://localhost:$p/health").Content } catch { "port $p health: not answering yet" }
}
