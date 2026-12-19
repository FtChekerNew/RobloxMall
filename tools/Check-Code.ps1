$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    New-Item -ItemType Directory -Force .cache | Out-Null
    $code = @((Get-ChildItem src -Recurse -File | Where-Object Extension -in '.luau', '.lua').FullName)
    $code += (Resolve-Path tests/Probe.luau).Path
    & ./tools/bin/stylua.exe --check $code
    if ($LASTEXITCODE) { throw 'StyLua failed' }
    if (!(Test-Path roblox.yml)) {
        & ./tools/bin/selene.exe generate-roblox-std
        if ($LASTEXITCODE) { throw 'Failed to generate Selene Roblox standard library' }
    }
    & ./tools/bin/selene.exe $code
    if ($LASTEXITCODE) { throw 'Selene failed' }
    & ./tools/bin/rojo.exe sourcemap default.project.json --include-non-scripts --output .cache/sourcemap.json
    if ($LASTEXITCODE) { throw 'Rojo sourcemap failed' }
    & ./tools/bin/luau-lsp.exe analyze --platform roblox --definitions '@roblox=tools/bin/roblox-globalTypes.d.luau' --sourcemap .cache/sourcemap.json $code
    if ($LASTEXITCODE) { throw 'Luau LSP failed' }
    Write-Output 'Code checks passed'
} finally {
    Pop-Location
}
