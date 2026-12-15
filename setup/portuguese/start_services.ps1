# Starts the WP3 orchestrator and the six TEF services (delivery 613d884, images unchanged)
# as pt-* containers on the ai-effect-services network, as described in the delivery's RUN.md.
# Ports are published on 127.0.0.1 only (18311-18316).
# pt-data-provision only gets data with the INESC credentials, which are passed from the
# current PowerShell session ($env:SENTINEL_HOST and so on) and never written to a file.
# Without them its /health reports the sources as disabled; the T3.4 runs do not need it.
$ErrorActionPreference = "Continue"
$R = "docker-registry.inesctec.pt/cpes/european-projects/aieffect/tef-services"
$tag = "613d884"
docker network create ai-effect-services 2>$null | Out-Null
docker volume create tef-models | Out-Null

function Start-Tef($name, $image, $port, $hostPort, [string[]]$extra) {
    docker rm -f $name 2>$null | Out-Null
    docker run -d --name $name --network ai-effect-services -p "127.0.0.1:${hostPort}:${port}" `
        -e "SELF_URL=http://${name}:${port}" @extra "$R/${image}:$tag" | Out-Null
    "started $name"
}
$auth = @("-e", "AUTH_ENABLED=False")
$models = @("-e", "SYNTHETIC_MODEL_ROOT=/app/models", "-v", "tef-models:/app/models")
$creds = @("-e", "SENTINEL_HOST", "-e", "SENTINEL_PORT", "-e", "SENTINEL_EMAIL", "-e", "SENTINEL_PASSWORD", "-e", "VCPES_HOST", "-e", "VCPES_PORT")

Start-Tef pt-data-provision  data_provision           600  18311 ($auth + $creds)
Start-Tef pt-knowledge-store knowledge_store          8000 18312 $auth
Start-Tef pt-model-training  synthetic_model_training 601  18313 ($auth + $models)
Start-Tef pt-synthetic-data  synthetic_data           600  18314 ($auth + $models)
Start-Tef pt-transforms      use_case_transforms      8000 18315 @()
Start-Tef pt-benchmark       benchmark-run            8962 18316 @()

& (Join-Path $PSScriptRoot "..\start_orchestrator.ps1")

Start-Sleep 10
foreach ($p in 18311..18316) {
    try { "port $p health: " + (Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$p/health").Content } catch { "port $p health: not answering yet" }
}
