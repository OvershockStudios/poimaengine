# SPDX-License-Identifier: Apache-2.0
# Use an authoring-enabled Windows preview installed or extracted from its release ZIP.
param([Parameter(Mandatory)][string]$Engine, [Parameter(Mandatory)][string]$Output, [switch]$WithSpillway)
$ErrorActionPreference = 'Stop'
$Engine = (Resolve-Path -LiteralPath $Engine).Path
New-Item -ItemType Directory -Path $Output | Out-Null
Push-Location $Output
$oldPath = $env:PATH
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
try {
    if (Get-Command python.exe -ErrorAction SilentlyContinue) { throw 'Python was found on PATH.' }
    $poima = Join-Path $Engine 'poima.exe'
    $vfx = Join-Path $Engine 'poima-vfx.cmd'
    function Invoke-Json([string]$Command, [int]$ExpectedExit, [string]$Evidence, [string[]]$Arguments) {
        $raw = & $Command @Arguments
        if ($LASTEXITCODE -ne $ExpectedExit) { throw "$Evidence returned $LASTEXITCODE`n$raw" }
        $raw | Set-Content -LiteralPath "$Evidence.json" -Encoding UTF8
        $raw | ConvertFrom-Json
    }
    $name = 'Beacon project'
    $created = Invoke-Json $poima 0 'created' @('project', 'create', $name, '--name', $name)
    $project = ($created.result.manifest -replace '/', '\')
    $world = Join-Path $name 'world.json'
    $sample = Invoke-Json $vfx 0 'sample' @('sample', '--project', $project)
    $before = (Get-FileHash -LiteralPath $world).Hash
    $arguments = @($sample.recipe, '--project', $project, '--id', [guid]::NewGuid().ToString('N'),
        '--request-id', [guid]::NewGuid().ToString('N'), '--base-revision', $sample.revision,
        '--position', 0, 1.5, -4, '--texture', $sample.texture)
    $plan = Invoke-Json $vfx 0 'plan' (@('plan') + $arguments)
    $preview = Invoke-Json $vfx 0 'preview' (@('preview') + $arguments)
    if ($plan.requested_births_per_press -ne 6 -or $preview.transaction.committed -ne $false -or
        (Get-FileHash -LiteralPath $world).Hash -cne $before) { throw 'Expected preview without mutation.' }
    $apply = Invoke-Json $vfx 0 'apply' (@('apply') + $arguments)
    if (!$apply.transaction.committed -or $apply.transaction.revision -ne ($sample.revision + 1)) { throw 'No applied revision.' }
    $after = (Get-FileHash -LiteralPath $world).Hash
    if ($after -ceq $before) { throw 'The applied recipe did not change the native world.' }
    $replay = Invoke-Json $vfx 0 'replay' (@('apply') + $arguments)
    if (!$replay.transaction.replayed) { throw 'Apply did not replay.' }
    $staleArguments = @($arguments)
    $requestValue = [Array]::IndexOf($staleArguments, '--request-id') + 1
    $staleArguments[$requestValue] = [guid]::NewGuid().ToString('N')
    $stale = Invoke-Json $vfx 1 'stale' (@('apply') + $staleArguments)
    if ($stale.error.code -ne -32009 -or (Get-FileHash -LiteralPath $world).Hash -cne $after) {
        throw 'Stale apply changed the native world.'
    }
    if ($WithSpillway) {
        $flowSample = Invoke-Json $vfx 0 'spillway-sample' @('sample', '--recipe', 'spillway-spray', '--project', $project)
        $flowPlan = Invoke-Json $vfx 0 'spillway-plan' @('plan', $flowSample.recipe, '--id',
            [guid]::NewGuid().ToString('N'), '--port', 'spill', '--texture', $flowSample.texture)
        $emitters = @($flowPlan.ops | Where-Object { $_.type -ceq 'ParticleEmitter' })
        if ($flowSample.texture -cne $sample.texture -or $flowPlan.flow_binding.status -cne 'unchecked' -or
            $flowPlan.port -cne 'spill' -or $emitters.Count -ne 2 -or
            @($emitters | Where-Object { $_.value.water_flow.port -cne 'spill' }).Count -ne 0 -or
            (Get-FileHash -LiteralPath $world).Hash -cne $after) {
            throw 'The installed Spillway sample did not bind both layers in a nonmutating plan.'
        }
    }
    [ordered]@{passed=$true; engine=$Engine; project=$project; path=$env:PATH; preview_revision=$sample.revision;
        applied_revision=$apply.transaction.revision; preview_world_sha256=$before; applied_world_sha256=$after;
        spillway_plan_checked=[bool]$WithSpillway} |
        ConvertTo-Json | Set-Content -LiteralPath 'report.json' -Encoding UTF8
}
finally {
    $env:PATH = $oldPath
    Pop-Location
}
