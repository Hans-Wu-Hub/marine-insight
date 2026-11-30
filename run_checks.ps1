$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

Write-Host "== 冒烟测试 ==" -ForegroundColor Cyan
python -m backend.smoke_test

Write-Host "== 回归评测 ==" -ForegroundColor Cyan
python -m backend.evaluate

Write-Host "== 端到端联调 ==" -ForegroundColor Cyan
python -m backend.integration_test
