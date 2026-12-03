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
$meshModule = Join-Path $Engine 'lighting\mesh_geometry.py'
$textureModule = Join-Path $Engine 'lighting\texture_sampling.py'
foreach ($file in @($engineExe, $bake, $sample, $meshModule, $textureModule, (Join-Path $Engine 'lighting\README.md'))) {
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
    if ($LASTEXITCODE -ne 0 -or "$help" -notmatch '--zone' -or "$help" -notmatch '--spot' -or "$help" -notmatch '--mesh-occluder') {
        throw 'Installed help did not list zone, spot and mesh occluder baking.'
    }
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
    $spot = '00000000000000000000000000000008'
    $donor = '00000000000000000000000000000006'
    $divider = '00000000000000000000000000000007'
    $spotPose = @{position = @(-1.5, 1.5, -4.8); rotation = @(0, 1, 0, 0); scale = @(1, 1, 1)}
    $spotOps = @(
        @{op = 'entity.create'; id = $spot; name = 'Spot facing the donor'},
        @{op = 'component.set'; id = $spot; type = 'Transform'; value = $spotPose},
        @{op = 'component.set'; id = $spot; type = 'Light'; value = @{
            kind = 'spot'; color = @(1, 0.8, 0.5); intensity = 20; enabled = $true
            inner_angle = 12; outer_angle = 28; range = 5
        }},
        @{op = 'component.set'; id = $donor; type = 'PbrMaterial'; value = @{
            base_color = @(0.7, 0.3, 0.12); emissive = @(0, 0, 0); metallic = 0
            roughness = 0.8; double_sided = $false
        }}
    )
    function Apply-SpotEdit($revision, $ops) {
        $edit = @{
            jsonrpc = '2.0'; id = 1; method = 'world.transact'
            params = @{base_revision = $revision; request_id = [guid]::NewGuid().ToString('N'); ops = @($ops)}
        } | ConvertTo-Json -Depth 12 -Compress
        $result = $edit | & $engineExe world $world | ConvertFrom-Json
        if (!$result.result.committed -or $result.result.revision -ne $revision + 1) {
            throw "Spot fixture edit failed: $($result.error.message)"
        }
        return $result.result.revision
    }
    $spotRevision = Apply-SpotEdit $saved.revision $spotOps
    $spotArgs = @($world, '--environment', $environment, '--box', $donor, '--box', $divider, '--spot', $spot,
        '--zone', '-4', '0', '-6', '-0.15', '3', '-0.8', '--zone', '0.15', '0', '-6', '4', '3', '-0.8',
        '--samples-per-axis', '768')
    $spotRequest = & $bake @spotArgs
    if ($LASTEXITCODE -ne 0) { throw 'Installed on-axis spot bake failed.' }
    $spotPlan = $spotRequest | ConvertFrom-Json
    $spotRequest | Set-Content -Encoding ASCII -LiteralPath (Join-Path $Output 'spot-request.json')
    $spotVolumes = $spotPlan.params.ops[0].value.irradiance_volumes
    $spotLit = ($spotVolumes[0].irradiance | ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    $spotMasked = ($spotVolumes[1].irradiance | ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    if ($spotPlan.params.base_revision -ne $spotRevision -or $spotLit -lt 0.04 -or $spotMasked -ne 0) {
        throw 'Expected spot irradiance on the lit side only.'
    }
    $spotApplied = $spotRequest | & $engineExe world $world | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or !$spotApplied.result.committed -or $spotApplied.result.revision -ne $spotRevision + 1) {
        throw "Native spot bake transaction failed: $($spotApplied.error.message)"
    }
    $spotPose.rotation = @(0, 0, 0, 1)
    $turned = Apply-SpotEdit $spotApplied.result.revision @(@{op = 'component.set'; id = $spot; type = 'Transform'; value = $spotPose})
    $awayRequest = & $bake @spotArgs
    if ($LASTEXITCODE -ne 0) { throw 'Installed off-axis spot bake failed.' }
    $awayPlan = $awayRequest | ConvertFrom-Json
    $awayRequest | Set-Content -Encoding ASCII -LiteralPath (Join-Path $Output 'spot-turned-request.json')
    $awayRed = ($awayPlan.params.ops[0].value.irradiance_volumes[0].irradiance |
        ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    if ($awayPlan.params.base_revision -ne $turned -or $awayRed -ne 0) {
        throw 'Turning the spot away left irradiance on its donor.'
    }
    $receipt = [ordered]@{
        revision_before = $arranged.result.revision
        revision_after = $saved.revision
        plan_leaves_world_unchanged = $true
        stale_rejected = $stale.error
        max_red_lit = $lit
        max_red_masked = $masked
        spot_bake_revision = $spotApplied.result.revision
        spot_max_red_lit = $spotLit
        spot_max_red_masked = $spotMasked
        spot_max_red_turned_away = $awayRed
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
