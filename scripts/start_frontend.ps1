param([int]$Port = 3000)
Set-Location (Join-Path $PSScriptRoot '../frontend')
$env:NEXT_TELEMETRY_DISABLED='1'
npm.cmd run dev -- --hostname 127.0.0.1 --port $Port
