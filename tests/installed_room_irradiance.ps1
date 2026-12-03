# SPDX-License-Identifier: Apache-2.0
param(
    [Parameter(Mandatory)][string]$Engine,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference = 'Stop'
$Engine = (Resolve-Path -LiteralPath $Engine).Path
$engineExe = Join-Path $Engine 'poima.exe'
$bake = Join-Path $Engine 'poima-room-bake.cmd'
$sample = Join-Path $Engine 'lighting\examples\two-zone-starter.jsonl'
foreach ($file in @($engineExe, $bake, $sample, (Join-Path $Engine 'lighting\README.md'))) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Required installed file missing: $file" }
}
if (Test-Path -LiteralPath $Output) { throw 'Use a new output directory.' }
$Output = (New-Item -ItemType Directory -Path $Output).FullName
$priorPath = $env:PATH
$priorPythonPath = $env:PYTHONPATH
Push-Location -LiteralPath $Output
try {
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:PYTHONPATH = $null
    $project = Join-Path $Output 'Irradiance Room'
    $help = & $bake --help
    if ($LASTEXITCODE -ne 0 -or "$help" -notmatch '--zone') { throw 'Installed help did not list zone baking.' }
    $created = & $engineExe project create $project --name 'Irradiance Room' | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or $created.status -ne 'ok') { throw 'Could not create the sample project.' }
    $world = Join-Path $project 'world.json'
    $arranged = Get-Content -Raw -LiteralPath $sample | & $engineExe world $world | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or !$arranged.result.committed) { throw "Sample scene failed: $($arranged.error.message)" }

    $environment = '00000000000000000000000000000004'
    $before = (Get-FileHash -LiteralPath $world).Hash
    $request = & $bake $world --environment $environment --box '00000000000000000000000000000001' `
        --box '00000000000000000000000000000006' --box '00000000000000000000000000000007' `
        --zone -4 0 -6 -0.15 3 -0.8 --zone 0.15 0 -6 4 3 -0.8
    if ($LASTEXITCODE -ne 0 -or (Get-FileHash -LiteralPath $world).Hash -ne $before) {
        throw 'Installed bake failed or changed the world before apply.'
    }
    $plan = $request | ConvertFrom-Json
    if ($plan.method -ne 'world.transact' -or $plan.params.base_revision -ne $arranged.result.revision) {
        throw 'Installed bake did not pin the arranged revision.'
    }
    $request | Set-Content -Encoding ASCII -LiteralPath (Join-Path $Output 'bake-request.json')
    $applied = $request | & $engineExe world $world | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or !$applied.result.committed -or $applied.result.revision -ne $arranged.result.revision + 1) {
        throw "Native transaction failed: $($applied.error.message)"
    }
    $after = (Get-FileHash -LiteralPath $world).Hash
    $plan.params.request_id = [guid]::NewGuid().ToString('N')
    $stale = $plan | ConvertTo-Json -Depth 16 -Compress | & $engineExe world $world | ConvertFrom-Json
    if ($stale.error.code -ne -32009 -or $stale.result.committed -or (Get-FileHash -LiteralPath $world).Hash -ne $after) {
        throw 'A stale bake unexpectedly changed the world.'
    }

    $saved = Get-Content -Raw -LiteralPath $world | ConvertFrom-Json
    $volumes = $saved.entities.$environment.components.LightingEnvironment.irradiance_volumes
    if (@($volumes).Count -ne 2 -or $volumes[0].minimum_m[0] -ne -4 -or $volumes[1].minimum_m[0] -ne 0.15) {
        throw 'Native world did not store the requested two zones.'
    }
    $lit = ($volumes[0].irradiance | ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    $masked = ($volumes[1].irradiance | ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    if ($lit -lt 0.5 -or $masked -ne 0) { throw 'Expected irradiance on the lit side only.' }
    $receipt = [ordered]@{
        revision_before = $arranged.result.revision
        revision_after = $saved.revision
        plan_leaves_world_unchanged = $true
        stale_rejected = $stale.error
        max_red_lit = $lit
        max_red_masked = $masked
        volumes = $volumes
    }
    $receipt | ConvertTo-Json -Depth 12 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $Output 'receipt.json')
    $receipt | ConvertTo-Json -Depth 12
}
finally {
    Pop-Location
    $env:PATH = $priorPath
    $env:PYTHONPATH = $priorPythonPath
}
