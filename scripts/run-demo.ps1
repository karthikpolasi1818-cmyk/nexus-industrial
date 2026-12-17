$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
.\.venv\Scripts\python.exe -m nexus.simulator --dataset demo --units 5 --cycles 130 --delay 0.2
