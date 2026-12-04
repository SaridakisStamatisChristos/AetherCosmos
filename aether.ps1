$ErrorActionPreference = "Stop"
$Py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { Write-Error "Run install.ps1 first"; exit 3 }
& $Py -m aethercosmos.cli @args
exit $LASTEXITCODE
