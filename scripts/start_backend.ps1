param([int]$Port = 8000)
Set-Location (Join-Path $PSScriptRoot '..')
& .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port $Port
