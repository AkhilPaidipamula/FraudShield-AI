$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
py -3.12 -m venv .venv
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Push-Location frontend
try { npm.cmd ci; if ($LASTEXITCODE) { exit $LASTEXITCODE } } finally { Pop-Location }
& .\.venv\Scripts\python.exe -c "from backend.app.db import migrate; migrate()"
