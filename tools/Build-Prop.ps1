$ErrorActionPreference = 'Stop'
$blender = Get-ChildItem (Join-Path $PSScriptRoot 'bin/blender-*/blender.exe') | Select-Object -First 1
if (!$blender) { throw 'Blender is missing from tools/bin' }
& $blender.FullName --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $PSScriptRoot 'vending.py')
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$project = Split-Path -Parent $PSScriptRoot
$python = Get-ChildItem (Join-Path $blender.DirectoryName '*/python/bin/python.exe') | Select-Object -First 1
if (!$python) { throw 'Embedded Blender Python not found' }
& $python.FullName (Join-Path $PSScriptRoot 'Inspect-GLB.py') (Join-Path $project 'models/export/OrbiSips.glb') (Join-Path $project 'models/export/OrbiSips-palette.json')
if ($LASTEXITCODE) { exit $LASTEXITCODE }
