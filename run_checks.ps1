$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Push-Location (Join-Path $root "java-backend")
try {
    Write-Host "== Java后端编译与集成测试 ==" -ForegroundColor Cyan
    mvn -q test
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
Write-Host "Java后端测试完成。" -ForegroundColor Green
