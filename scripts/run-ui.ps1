$ErrorActionPreference = "Stop"
Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) "frontend")
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
