$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "A native command failed: $LASTEXITCODE" } }
Write-Host "Checking Python, Node, Git and local ports..."
py -3.12 --version; Check-Exit
node --version; Check-Exit
npm.cmd --version; Check-Exit
git --version; Check-Exit
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object LocalPort -in 8000,3000,1883,9092,9090,3001 | Select-Object LocalAddress,LocalPort,OwningProcess
if (!(Test-Path .env)) {
  $secret = py -3.12 -c "import secrets;print(secrets.token_urlsafe(48))"
  $admin = py -3.12 -c "import secrets;print(secrets.token_urlsafe(18))"
  $viewer = py -3.12 -c "import secrets;print(secrets.token_urlsafe(18))"
  $lines = @("NEXUS_SECRET=$secret","NEXUS_ADMIN_PASSWORD=$admin","NEXUS_VIEWER_PASSWORD=$viewer","NEXUS_DB=data/nexus.sqlite","NEXUS_ARTIFACT=artifacts/model.joblib","NEXUS_ORIGIN=http://localhost:3000")
  [IO.File]::WriteAllLines((Join-Path (Get-Location) ".env"),$lines,(New-Object System.Text.UTF8Encoding($false)))
}
if (!(Test-Path .venv\Scripts\python.exe)) { py -3.12 -m venv .venv; Check-Exit }
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install --upgrade pip; Check-Exit
& $python -m pip install -r requirements-dev.txt; Check-Exit
$env:OMP_NUM_THREADS="2"
$env:OPENBLAS_NUM_THREADS="2"
if (!(Test-Path artifacts/model.joblib)) { & $python -m nexus.train --dataset demo; Check-Exit }
if ((Get-Content artifacts/model.json -Raw | ConvertFrom-Json).dataset -eq "demo") {
  & $python -m unittest discover -s tests -v; Check-Exit
} else { Write-Host "Existing C-MAPSS artifact found. Skipping demo-specific integration test; artifact preserved." }
& $python -m pip freeze | Set-Content -Encoding utf8 installed-python.txt
Push-Location frontend
try {
  if (Test-Path package-lock.json) { npm.cmd ci; Check-Exit } else { npm.cmd install; Check-Exit }
  npm.cmd run typecheck; Check-Exit
} finally { Pop-Location }
Write-Host "Setup complete. Local login passwords (keep private):"
Get-Content .env | Select-String "NEXUS_(ADMIN|VIEWER)_PASSWORD="
Write-Host "Open three terminals: scripts/run-api.ps1, scripts/run-ui.ps1, scripts/run-demo.ps1"
