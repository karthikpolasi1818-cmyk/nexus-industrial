$ErrorActionPreference="Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
Write-Host "Stop API, simulator and UI before switching domains."
$python=".\.venv\Scripts\python.exe"
& $python -m pip install xgboost==3.0.2
if ($LASTEXITCODE -ne 0) { throw "XGBoost install failed" }
& $python -m nexus.data cmapss
if ($LASTEXITCODE -ne 0) { throw "Download failed. Obtain FD001 files from official NASA catalog and rerun training command." }
& $python -m nexus.train --dataset cmapss --artifact artifacts/cmapss.joblib
if ($LASTEXITCODE -ne 0) { throw "Training failed" }
$file = Join-Path (Get-Location) ".env"
$lines = Get-Content $file | ForEach-Object {
  if ($_ -match '^NEXUS_DB=') { "NEXUS_DB=data/cmapss.sqlite" }
  elseif ($_ -match '^NEXUS_ARTIFACT=') { "NEXUS_ARTIFACT=artifacts/cmapss.joblib" }
  else { $_ }
}
[IO.File]::WriteAllLines($file,[string[]]$lines,(New-Object System.Text.UTF8Encoding($false)))
Write-Host "Start API again, then: .\.venv\Scripts\python.exe -m nexus.simulator --dataset cmapss --units 5 --cycles 100 --delay 0.2"
