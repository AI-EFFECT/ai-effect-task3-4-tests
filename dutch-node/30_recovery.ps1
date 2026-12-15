# HTD-03 TS 03.02: restart the synthesizer, time until healthy, then 2 jobs (cold and warm).
$t = Get-Date; docker restart synthetic-data | Out-Null
do { Start-Sleep -Milliseconds 500
     try { $ok = (Invoke-WebRequest -UseBasicParsing http://localhost:18411/health -TimeoutSec 2).StatusCode -eq 200 } catch { $ok = $false }
} until ($ok -or ((Get-Date) - $t).TotalSeconds -gt 300)
"synthesizer healthy after $([math]::Round(((Get-Date) - $t).TotalSeconds, 1)) s"
python -u (Join-Path $PSScriptRoot "_measure_dutch.py") synth --repeat 2
