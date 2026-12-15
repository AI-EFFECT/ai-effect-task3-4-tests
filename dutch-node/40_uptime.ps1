# HTD-03 TS 03.01: health of synthesizer (18411) and benchmark (18412) every 30 s for 30 min.
$n = 0; $s = 0; $b = 0
1..60 | ForEach-Object { $n++
  try { if ((Invoke-WebRequest -UseBasicParsing http://localhost:18411/health -TimeoutSec 5).StatusCode -eq 200) { $s++ } } catch {}
  try { if ((Invoke-WebRequest -UseBasicParsing http://localhost:18412/health -TimeoutSec 5).StatusCode -eq 200) { $b++ } } catch {}
  if ($n % 10 -eq 0) { "$n checks: synth $([math]::Round(100 * $s / $n, 1)) %, benchmark $([math]::Round(100 * $b / $n, 1)) %" }
  Start-Sleep 30 }
"AVAILABILITY over $n checks: synth $([math]::Round(100 * $s / $n, 1)) %, benchmark $([math]::Round(100 * $b / $n, 1)) %"
