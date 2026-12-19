param([switch]$Test)
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $project = if ($Test) { 'setup.project.json' } else { 'default.project.json' }
    & ./tools/bin/rojo.exe serve $project --address 127.0.0.1 --port 34872
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
