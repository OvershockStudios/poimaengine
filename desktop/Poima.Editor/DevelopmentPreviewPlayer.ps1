# SPDX-License-Identifier: Apache-2.0
param([string]$Replay, [string]$Report)
$ErrorActionPreference = 'Stop'

function Get-Digest([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Find-HostFxr {
    foreach ($root in @($env:DOTNET_ROOT_X64, $env:DOTNET_ROOT, "$env:ProgramW6432\dotnet")) {
        if (!$root -or !(Test-Path -LiteralPath "$root\shared\Microsoft.NETCore.App" -PathType Container)) { continue }
        $shared = Get-ChildItem -LiteralPath "$root\shared\Microsoft.NETCore.App" -Directory -Filter '10.*' |
            Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'coreclr.dll') }
        if (!$shared -or !(Test-Path -LiteralPath "$root\host\fxr" -PathType Container)) { continue }
        $runtime = Get-ChildItem -LiteralPath "$root\host\fxr" -Directory -Filter '10.*' |
            Where-Object { $_.Name -match '^10\.\d+\.\d+$' -and (Test-Path -LiteralPath (Join-Path $_.FullName 'hostfxr.dll')) } |
            Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1
        if ($runtime) { return (Join-Path $runtime.FullName 'hostfxr.dll') }
    }
    throw 'Install the x64 .NET 10 Runtime to play this development build.'
}

function Invoke-World([string]$Method, $Parameters) {
    $script:requestId++
    $request = @{ jsonrpc = '2.0'; id = $script:requestId; method = $Method; params = $Parameters }
    $data = [Text.Encoding]::UTF8.GetBytes(($request | ConvertTo-Json -Depth 20 -Compress) + "`n")
    $stdin = $process.StandardInput.BaseStream
    $stdin.Write($data, 0, $data.Length)
    $stdin.Flush()
    $line = $process.StandardOutput.ReadLine()
    if (!$line) { throw "The native player closed during $Method." }
    $reply = $line | ConvertFrom-Json
    if ($reply.id -ne $script:requestId) { throw "Unexpected native player reply during $Method." }
    if ($reply.error) { throw $reply.error.message }
    return $reply.result
}

$process = $null
$scratch = $null
$code = 1
try {
    $metadata = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'development-preview.json') -Raw | ConvertFrom-Json
    if ($metadata.format -cne 'poima.development-preview' -or $metadata.version -ne 1) {
        throw 'This development build has an unsupported manifest.'
    }
    $hostfxr = Find-HostFxr
    if ($Replay) {
        # Windows PowerShell 5.1 can decorate ConvertFrom-Json arrays with
        # extended properties that reserialize as an object instead of an array.
        Add-Type -AssemblyName System.Web.Extensions
        $json = [System.Web.Script.Serialization.JavaScriptSerializer]::new()
        $sequence = $json.DeserializeObject([IO.File]::ReadAllText($Replay))
        if ($sequence -isnot [array]) { throw 'Replay input must be a JSON array of semantic steps.' }
    }
    if ($Report) {
        $Report = [IO.Path]::GetFullPath($Report)
        if (Test-Path -LiteralPath $Report) { throw 'The play report must name a new file.' }
    }
    $scratch = Join-Path ([IO.Path]::GetTempPath()) ('poima-development-player-' + [Guid]::NewGuid().ToString('N'))
    $null = New-Item -ItemType Directory -Path $scratch
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Game') -Destination $scratch -Recurse
    $game = Join-Path $scratch 'Game'
    $managed = Join-Path $scratch 'Managed'
    $null = New-Item -ItemType Directory -Path $managed
    $bridgeFiles = @('Poima.Gameplay.dll','Poima.ManagedBridge.dll','Poima.ManagedBridge.deps.json','Poima.ManagedBridge.runtimeconfig.json')
    foreach ($name in @('ProjectGameplay.dll') + $bridgeFiles) {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot "Managed\$name") -Destination $managed
        $digest = if ($name -ceq 'ProjectGameplay.dll') { $metadata.assembly_sha256 } else { $metadata.bridge.$name }
        if ((Get-Digest (Join-Path $managed $name)) -cne $digest) {
            throw "The bundled $name changed."
        }
    }
    $assembly = Join-Path $managed 'ProjectGameplay.dll'
    $binary = Join-Path $game 'runtime\bin\poima.exe'
    $manifest = Join-Path $game 'game.json'
    if ((Get-Digest $binary) -cne $metadata.player_sha256) { throw 'The bundled native player changed.' }
    $inspected = (& $binary game inspect $manifest --expected-bundle-sha256 $metadata.scene_bundle_sha256) | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or !$inspected.result) { throw 'The frozen game scene or its native runtime did not pass inventory verification.' }
    $scene = $inspected.result
    $world = Join-Path $game $scene.entry.world

    $start = [Diagnostics.ProcessStartInfo]::new($binary, ('world "' + $world + '"'))
    $start.WorkingDirectory = $game
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.StandardOutputEncoding = [Text.Encoding]::UTF8
    $start.StandardErrorEncoding = [Text.Encoding]::UTF8
    $process = [Diagnostics.Process]::Start($start)
    $stderr = $process.StandardError.ReadToEndAsync()
    $script:requestId = 0
    $session = [Guid]::NewGuid().ToString('N')
    $null = Invoke-World 'runtime.start' @{ session_id = $session; revision = [long]$metadata.revision }
    $loaded = Invoke-World 'runtime.gameplay.load' @{
        session_id = $session; request_id = [Guid]::NewGuid().ToString('N'); expected_tick = 0
        expected_revision = 0; expected_structure_revision = 0; hostfxr = $hostfxr
        bridge = Join-Path $managed 'Poima.ManagedBridge.dll'; assembly = $assembly; type = 'ProjectGameplay.Game'
    }
    if ($loaded.module.backend -cne 'coreclr' -or $loaded.module.assembly_sha256 -cne $metadata.assembly_sha256) {
        throw 'The native player loaded a different development build.'
    }

    $play = @{
        session_id = $session; request_id = [Guid]::NewGuid().ToString('N'); expected_tick = 0
        expected_structure_revision = $loaded.structure_revision; camera = $scene.entry.camera
        audio = [bool]$scene.audio; mode = 'interactive'
    }
    if ($scene.entry.controller) { $play.controller = $scene.entry.controller }
    if ($scene.input_profile) { $play.input_profile = Join-Path $game $scene.input_profile }
    if ($Replay) { $play.mode = 'replay'; $play.sequence = $sequence }
    $played = Invoke-World 'runtime.play' $play
    if (!$played.success) { throw ('The native player stopped with an error: ' + $played.error) }
    if ($Replay -and $played.stop_reason -cne 'replay_complete') { throw 'The development replay did not complete.' }
    $final = Invoke-World 'runtime.gameplay.inspect' @{
        session_id = $session; tick = $played.tick; include_schema = $true
    }
    $null = Invoke-World 'runtime.stop' @{ session_id = $session }
    $process.StandardInput.Close()
    if (!$process.WaitForExit(10000) -or $process.ExitCode -ne 0) { throw 'The native player did not close cleanly.' }
    $result = [ordered]@{
        assembly_sha256 = $loaded.module.assembly_sha256; scene_bundle_sha256 = $metadata.scene_bundle_sha256
        hostfxr = $hostfxr; initial_values = $loaded.module.values; observed_values = $final.module.values
        play = $played; native_exit = $process.ExitCode
    }
    if ($Report) {
        $options = [Text.UTF8Encoding]::new($false)
        $stream = [IO.File]::Open($Report, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        try {
            $data = $options.GetBytes(($result | ConvertTo-Json -Depth 20) + [Environment]::NewLine)
            $stream.Write($data, 0, $data.Length)
        } finally { $stream.Dispose() }
    }
    $code = 0
}
catch {
    [Console]::Error.WriteLine($_.Exception.Message)
}
finally {
    if ($process) {
        if (!$process.HasExited) {
            $process.StandardInput.Close()
            if (!$process.WaitForExit(3000)) { $process.Kill(); $process.WaitForExit() }
        }
        if ($stderr -and $stderr.Result) { [Console]::Error.WriteLine($stderr.Result.Trim()) }
        $process.Dispose()
    }
    if ($scratch) { Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction SilentlyContinue }
}
exit $code
