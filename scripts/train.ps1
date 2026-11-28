$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$env:OMP_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='1'
foreach ($module in @('ml.prepare','ml.eda','ml.train','scripts.generate_test_data','scripts.ml_reports','scripts.notebooks')) {
  & .\.venv\Scripts\python.exe -m $module
  if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
