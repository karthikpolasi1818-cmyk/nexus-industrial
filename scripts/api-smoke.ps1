$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$base = "http://localhost:8000"
$password = ((Get-Content .env | Where-Object { $_ -match '^NEXUS_ADMIN_PASSWORD=' }) -split "=",2)[1]
$login = Invoke-RestMethod -Method Post -Uri "$base/api/v1/auth/login" -ContentType "application/json" -Body (@{username="admin";password=$password} | ConvertTo-Json)
$headers = @{Authorization="Bearer $($login.access_token)"}
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/ready"
Invoke-RestMethod "$base/metrics"
$version = Invoke-RestMethod "$base/api/v1/models" -Headers $headers
$version | ConvertTo-Json -Depth 8
$fleet = Invoke-RestMethod "$base/api/v1/equipment" -Headers $headers
Invoke-RestMethod "$base/api/v1/summary" -Headers $headers
Invoke-RestMethod "$base/api/v1/alerts" -Headers $headers
Invoke-RestMethod "$base/api/v1/drift" -Headers $headers
Invoke-RestMethod "$base/api/v1/maintenance" -Headers $headers
if ($fleet.Count -gt 0) {
  $eid=$fleet[0].id
  Invoke-RestMethod "$base/api/v1/equipment/$eid" -Headers $headers
  Invoke-RestMethod "$base/api/v1/equipment/$eid/history" -Headers $headers
  Invoke-RestMethod -Method Post "$base/api/v1/twin/$eid/scenario" -Headers $headers -ContentType "application/json" -Body (@{load=1.1;temperature_delta=5;intervention=$true} | ConvertTo-Json)
  Write-Host "To propose maintenance intentionally: Invoke-RestMethod -Method Post '$base/api/v1/maintenance/$eid' -Headers `$headers"
  Write-Host "No maintenance action is executed by this smoke script."
}
Invoke-WebRequest "$base/api/v1/reports/fleet.csv" -Headers $headers -OutFile "data/fleet-report.csv"
