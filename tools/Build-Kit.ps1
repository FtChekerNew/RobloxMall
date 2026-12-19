$ErrorActionPreference = 'Stop'
$blender = Get-ChildItem (Join-Path $PSScriptRoot 'bin/blender-*/blender.exe') | Select-Object -First 1
if (!$blender) { throw 'Blender is missing from tools/bin' }
& $blender.FullName --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $PSScriptRoot 'blender_mall_kit.py')
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output 'Blender MallKit exported and rendered'
