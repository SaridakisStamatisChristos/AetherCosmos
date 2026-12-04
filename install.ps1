param(
    [switch]$CoreOnly,
    [switch]$Offline,
    [string]$Wheelhouse = "",
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Invoke-Checked {
    param([string]$Exe,[string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $Exe (exit $LASTEXITCODE)" }
}
Invoke-Checked $Python @("-c","import sys; assert sys.version_info[:2] in ((3,11),(3,12)), 'Python 3.11/3.12 required'")
$Py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { Invoke-Checked $Python @("-m","venv",".venv") }
$Version = & $Py -c "import sys; assert sys.version_info[:2] in ((3,11),(3,12)); print(str(sys.version_info.major)+str(sys.version_info.minor))"
if ($LASTEXITCODE -ne 0) { throw "Unsupported existing venv Python" }
$Lock = Join-Path $PSScriptRoot "locks\win-py$Version.txt"
if ($CoreOnly) { $Lock = Join-Path $PSScriptRoot "locks\core.txt" }
$PipArgs = @()
if ($Offline) {
    if (-not $Wheelhouse -or -not (Test-Path -LiteralPath $Wheelhouse -PathType Container)) { throw "Offline installation requires a wheelhouse" }
    Invoke-Checked $Py @("scripts/verify_wheelhouse.py",$Wheelhouse)
    $PipArgs += @("--no-index","--find-links",$Wheelhouse)
    $env:PIP_NO_INDEX = "1"
}
Invoke-Checked $Py (@("-m","pip","install") + $PipArgs + @("--only-binary=:all:","-r",$Lock))
Invoke-Checked $Py (@("-m","pip","install") + $PipArgs + @("--no-build-isolation","--no-deps",$PSScriptRoot))
Invoke-Checked $Py @("-m","pip","check")
Invoke-Checked $Py @("-m","aethercosmos.cli","doctor","--json")
Write-Host "Installed local AetherCosmos. Run .\aether.ps1 studio or .\aether.ps1 --help."
