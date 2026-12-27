param(
    [int]$Port = 4173,
    [switch]$Rebuild
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$javaDir = Join-Path $root "java-backend"
$jar = Join-Path $javaDir "target\marine-insight-java.jar"

if ($Rebuild -or -not (Test-Path -LiteralPath $jar)) {
    Push-Location $javaDir
    try {
        mvn -q -DskipTests package
        if ($LASTEXITCODE -ne 0) { throw "Java后端构建失败" }
    } finally {
        Pop-Location
    }
}

$env:PORT = [string]$Port
$env:MARINE_PROJECT_ROOT = $root
Set-Location $root
java "-Dfile.encoding=UTF-8" "-Dstdout.encoding=UTF-8" -jar $jar
