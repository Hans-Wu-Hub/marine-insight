param(
    [int]$Port = 4173
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$venvDir = Join-Path $PSScriptRoot ".venv"
if (-not (Test-Path $venvDir)) {
    python -m venv $venvDir
}

$python = Join-Path $venvDir "Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

& $python -m pip install -q -r backend\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
$env:PORT = [string]$Port
& $python -m backend.app
