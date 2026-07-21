# Industrial Brain AI — start both servers in separate windows
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit","-Command","cd `"$root\backend`"; ./run.ps1"
Start-Sleep -Seconds 3
Start-Process powershell -ArgumentList "-NoExit","-Command","cd `"$root\frontend`"; npm install; npm run dev"
Write-Host "`nIndustrial Brain AI starting in two PowerShell windows."
Write-Host "Backend  : http://localhost:8000  (docs: /docs)"
Write-Host "Frontend : http://localhost:5173"
