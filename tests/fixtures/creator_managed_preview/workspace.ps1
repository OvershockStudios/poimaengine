# SPDX-License-Identifier: Apache-2.0
# Uses the shared Creator workspace controls and owns one SDK-only test window.
function Install-ManagedPreviewTestHost($Sdk, $Stage) {
    $fixture = Join-Path $PSScriptRoot 'Poima.CreatorManagedPreview.Host.csproj'
    $hostOutput = Join-Path $run 'sdk-host'
    $fixtureSource = (New-Item -ItemType Directory -Path (Join-Path $run 'sdk-host-source')).FullName
    Copy-Item -LiteralPath $fixture, (Join-Path $PSScriptRoot 'Program.cs') -Destination $fixtureSource
    $fixture = Join-Path $fixtureSource (Split-Path -Leaf $fixture)
    $buildArguments = @('build', $fixture, '--output', $hostOutput, '--disable-build-servers', '-p:NuGetAudit=false',
        "-p:PoimaPackage=$Stage", "-p:RestoreSources=$fixtureSource")
    & $Sdk @buildArguments | Set-Content -LiteralPath (Join-Path $run 'sdk-host-build.txt')
    if ($LASTEXITCODE -ne 0) { throw 'The SDK-only Creator test host did not build.' }
    Get-ChildItem -LiteralPath $hostOutput -Filter 'Poima.CreatorManagedPreview.Host.*' | Copy-Item -Destination $Stage
    # The native bridge cohosts CoreCLR with the Creator process. Launch with
    # the package's own runtime and dependency configuration.
    foreach ($extension in @('runtimeconfig.json', 'deps.json')) {
        $runtimeFile = Join-Path $Stage "Poima.Editor.$extension"
        Copy-Item -LiteralPath $runtimeFile -Destination (Join-Path $Stage "Poima.CreatorManagedPreview.Host.$extension") -Force
    }
    return (Join-Path $Stage 'Poima.CreatorManagedPreview.Host.exe')
}

function Exercise-ManagedPreview {
    $peer = (Resolve-Path -LiteralPath $CodexManagedPreview).Path
    $sdk = if ($ManagedPreviewDotnet) { (Resolve-Path -LiteralPath $ManagedPreviewDotnet).Path } else {
        (Get-Command dotnet.exe -CommandType Application -ErrorAction Stop).Source
    }
    $trace = (New-Item -ItemType Directory -Path (Join-Path $run 'managed-preview-trace')).FullName
    $stage = $package
    if (!$WithInstalledPreviewToolchain -or $WithDevelopmentPreviewExport) {
        $stage = Join-Path $run 'engine'
        Copy-Item -LiteralPath $package -Destination $stage -Recurse
    }
    $cli = Join-Path $stage 'poima.exe'
    if ($WithInstalledPreviewToolchain) {
        $contextHost = Join-Path $stage (Split-Path -Leaf $exe)
    } else {
        $contextHost = Install-ManagedPreviewTestHost $sdk $stage
    }
    $report.checks.managed_preview = [ordered]@{
        prerequisite_fixture = if ($WithInstalledPreviewToolchain) { 'Normal Creator startup with installed x64 SDK, MSVC and Windows SDK' } else {
            'Installed x64 .NET SDK with MSVC and Windows SDK capability omitted in the test host'
        }
        peer_sha256 = (Get-FileHash -LiteralPath $peer).Hash.ToLowerInvariant()
        host_sha256 = (Get-FileHash -LiteralPath $contextHost).Hash.ToLowerInvariant()
    }

    $create = & $cli project create (Split-Path -Parent $manifest) --name $name --gameplay
    $creationExit = $LASTEXITCODE
    $create | Set-Content -LiteralPath (Join-Path $run 'managed-create.json') -Encoding UTF8
    if ($creationExit -ne 0) { throw 'The native starter project did not create.' }
    $initial = Inspect-Project
    $endpoint = 'poima-sdk-preview-' + [guid]::NewGuid().ToString('N')
    $source = Join-Path (Split-Path -Parent $manifest) 'gameplay-src\Game.cs'
    $projectFile = Join-Path (Split-Path -Parent $manifest) 'gameplay-src\Game.csproj'
    # An agent preview compiles the selected source with a fixed project. This
    # deliberately invalid import would fail if it evaluated the authored project.
    [IO.File]::WriteAllText($projectFile, '<Project><Import Project="unavailable-test-target.props"/></Project>')

    function Send-ManagedPrompt($Text, $Marker) {
        Set-ControlText 'Agent prompt' $Text
        Invoke-Control 'Agent Send'
        $null = Wait-For $Marker {
            (Find-Control 'Agent Send' -Enabled) -and (Get-ControlText 'Agent transcript').Contains($Marker)
        } 75
    }
    function Read-ManagedNative($Method, $Params, $Label, [switch]$ExpectError) {
        $request = @{jsonrpc = '2.0'; id = $Label; method = $Method; params = $Params} | ConvertTo-Json -Compress -Depth 10
        $raw = $request | & $cli connect $endpoint --timeout-ms 3000
        $code = $LASTEXITCODE
        $reply = $raw | ConvertFrom-Json
        [ordered]@{ request = $request; stdout = @($raw); reply = $reply; exit_code = $code } |
            ConvertTo-Json -Depth 30 | Set-Content -LiteralPath (Join-Path $run "$Label.json") -Encoding UTF8
        if ($reply.id -cne $Label -or ($ExpectError -and !$reply.error) -or (!$ExpectError -and ($code -ne 0 -or !$reply.result))) {
            throw "Unexpected native response for $Method."
        }
        if ($ExpectError) { return $reply.error }
        return $reply.result
    }
    function Read-Build($Label) {
        $receipt = Get-Content -LiteralPath (Join-Path $trace "build-$Label.json") -Raw | ConvertFrom-Json
        $actual = Inspect-Project
        if ($receipt.state -cne 'built' -or $receipt.playtest -cne 'not_run' -or
            $receipt.assembly_sha256 -cnotmatch '^[0-9a-f]{64}$' -or $receipt.project_id -cne $actual.project_id -or
            $receipt.revision -ne $actual.revision -or $receipt.manifest_sha256 -cne $actual.manifest_sha256 -or
            $receipt.world_sha256 -cne $actual.world_sha256 -or
            $receipt.source_sha256 -cne (Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant()) {
            throw "Build $Label did not bind the on-disk source, project and untested assembly."
        }
        return $receipt
    }

    function Read-Headless($Label, $Built) {
        $observation = Get-Content -LiteralPath (Join-Path $trace "headless-$Label.json") -Raw | ConvertFrom-Json
        if ($observation.state -cne 'completed' -or $observation.mode -cne 'headless' -or
            $observation.ticks -ne 16 -or ($observation.step_end_ticks -join ',') -cne '1,15,16') {
            throw "Invalid native headless completion for $Label."
        }
        foreach ($field in @('project_id', 'revision', 'manifest_sha256', 'world_sha256', 'source_sha256', 'assembly_sha256')) {
            if ($observation.$field -cne $Built.$field) { throw "Headless $Label did not bind build B's $field." }
        }
        $entry = (Inspect-Project).entry.controller
        if ($observation.initial_values.Uses -ne 43 -or $observation.initial_player.entity -cne $entry -or
            $observation.observed_player.entity -cne $entry -or $observation.initial_player.tick -ne 0 -or
            $observation.observed_player.tick -ne 16 -or $observation.initial_player.state -cne 'present' -or
            $observation.observed_player.state -cne 'present' -or $observation.initial_player.position.Count -ne 3 -or
            $observation.observed_player.position.Count -ne 3) {
            throw "Headless $Label did not observe the same live starter controller and state."
        }
        return $observation
    }

    $owner = $null
    $window = $null
    try {
        $start = [Diagnostics.ProcessStartInfo]::new($contextHost)
        $start.UseShellExecute = $false
        $start.WorkingDirectory = $stage
        $start.Arguments = if ($WithInstalledPreviewToolchain) {
            ('--creator "{0}" --endpoint "{1}" --projects "{2}" --software-ui --samples 1' -f $manifest, $endpoint, $projects)
        } else {
            ('"{0}" "{1}" "{2}"' -f $manifest, $endpoint, $sdk)
        }
        $start.EnvironmentVariables['POIMA_TEST_CODEX_MANAGED_PREVIEW_TRACE'] = $trace
        $temp = (New-Item -ItemType Directory -Path (Join-Path $run 'process-temp')).FullName
        $start.EnvironmentVariables['TEMP'] = $temp
        $start.EnvironmentVariables['TMP'] = $temp
        $owner = [Diagnostics.Process]::Start($start)
        $window = Wait-For 'the SDK-only Creator window' { Find-Window "$name*Poima Creator" } 40
        if ($WithInstalledPreviewToolchain) {
            $null = Wait-For 'ordinary C# build action' { Find-Control 'Build C# and play' -Enabled }
            $null = Wait-For 'standalone build action' { Find-Control 'Export Windows build' -Enabled }
            $policy = Read-ManagedNative 'development.profiles' @{} 'managed-installed-profile'
            $full = @($policy.profiles | Where-Object {
                $_.name -ceq 'creator' -and $_.publish -and $_.gameplay_adopt -and $_.gameplay_source -and !$_.precompiled_only
            })
            if ($full.Count -ne 1) { throw 'Normal Creator startup did not discover the installed Native AOT tools.' }
            $read = Read-ManagedNative 'project.source.read' @{
                profile = 'creator'; project = 'project.poimaproject'; path = 'gameplay-src/Game.cs'
            } 'managed-installed-source-read'
            if ($read.sha256 -cne (Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant()) {
                throw 'The installed profile did not serve the exact C# source through its existing route.'
            }
            $report.checks.managed_preview.installed_profile = $full[0]
        }
        $settings = Wait-For 'Connection settings' { Find-Control 'Connection settings' -Enabled }
        $expander = $settings.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern)
        $expander.Expand()
        Set-ControlText 'Codex executable' $peer
        if ($WithInstalledPreviewToolchain) {
            $null = Wait-For 'installed Native AOT status' { Find-Control 'C# gameplay builds are ready.' }
        }
        $setting = Wait-For 'managed preview permission' { Find-Control 'Agent allow managed preview' -Enabled }
        $toggle = $setting.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern)
        if ($toggle.Current.ToggleState -ne [Windows.Automation.ToggleState]::Off) { throw 'Preview permission must default off.' }
        $expander.Collapse()
        Invoke-Control 'Agent Connect'
        Send-ManagedPrompt 'Check ungranted preview access.' 'SDK_PREVIEW_PERMISSION_OFF'
        Invoke-Control 'Agent Disconnect'
        $null = Wait-For 'the disabled peer to retire' { Find-Control 'Agent Connect' -Enabled }
        $expander.Expand()
        $setting = Wait-For 'managed preview permission' { Find-Control 'Agent allow managed preview' -Enabled }
        $shell = Wait-For 'shell access option' { Find-Control 'Allow Codex shell access' -Enabled }
        $shellToggle = $shell.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern)
        $shellToggle.Toggle()
        $setting.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern).Toggle()
        if ($shell.Current.IsEnabled -or $shellToggle.Current.ToggleState -ne [Windows.Automation.ToggleState]::Off) {
            throw 'Headless gameplay permission did not clear shell access.'
        }
        foreach ($approval in @('Agent allow gameplay builds', 'Agent allow source edits', 'Agent allow gameplay checks')) {
            $control = Wait-For $approval { Find-Control $approval }
            $separate = $control.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern)
            if ($separate.Current.ToggleState -ne [Windows.Automation.ToggleState]::Off) {
                throw "Managed preview consent also enabled $approval."
            }
        }
        $expander.Collapse()
        Invoke-Control 'New chat'

        Send-ManagedPrompt 'Edit the starter and build the preview.' 'SDK_PREVIEW_BUILT_A'
        $a = Read-Build 'a'
        $report.checks.managed_preview.build_a = $a
        $before = [IO.File]::ReadAllText($source)
        $edited = $before.Replace('Uses = 37', 'Uses = 43')
        if ($edited -ceq $before) { throw 'The agent did not write the planned source.' }
        [IO.File]::WriteAllText($source, $edited)
        if ((Inspect-Project).revision -ne $initial.revision) { throw 'Editing C# moved the scene revision.' }
        Invoke-Control 'Play C# preview'
        $null = Wait-For 'stale C# preview refusal' {
            $status = Find-ControlId 'preview-status'
            $status -and $status.Current.Name -like 'The starter C# source changed after the preview was built*'
        }
        $stale = Read-ManagedNative 'desktop.inspect' @{} 'managed-stale'
        if ($stale.playback.state -cne 'stopped' -or $stale.views.game.frames_presented -ne 0 -or $stale.gameplay.profile) {
            throw 'Creator loaded or presented the stale agent build.'
        }

        Send-ManagedPrompt 'Build my external edit.' 'SDK_PREVIEW_BUILT_AND_PLAYTESTED_B'
        $b = Read-Build 'b'
        $report.checks.managed_preview.build_b = $b
        if ($a.revision -ne $b.revision -or $a.source_sha256 -ceq $b.source_sha256 -or $a.assembly_sha256 -ceq $b.assembly_sha256) {
            throw 'The rebuilt preview does not reflect the new source at the same scene revision.'
        }
        $idle = Read-Headless 'idle' $b
        $moving = Read-Headless 'movement' $b
        $idleStart = $idle.initial_player.position
        $idleEnd = $idle.observed_player.position
        $moveStart = $moving.initial_player.position
        $moveEnd = $moving.observed_player.position
        $forward = $moveStart[2] - $moveEnd[2]
        if (($idleStart -join ',') -cne ($moveStart -join ',') -or
            [Math]::Abs($idleEnd[0] - $idleStart[0]) -gt 0.000001 -or
            [Math]::Abs($idleEnd[2] - $idleStart[2]) -gt 0.000001 -or
            [Math]::Abs($moveEnd[1] - $idleEnd[1]) -gt 0.00001 -or
            $forward -lt 0.5 -or $forward -gt 1.2 -or
            $idle.observed_values.Uses -ne 43 -or $moving.observed_values.Uses -ne 45) {
            throw 'The matched headless movement and idle runs did not produce the expected input-dependent results.'
        }
        $desktop = Read-ManagedNative 'desktop.inspect' @{} 'managed-after-headless'
        if ($desktop.playback.state -cne 'stopped' -or $desktop.views.game.frames_presented -ne 0 -or $desktop.gameplay.profile) {
            throw 'The headless tests changed the separate desktop playback owner.'
        }
        $report.checks.managed_preview.headless = @{ idle = $idle; movement = $moving; forward_metres = $forward }

        $policy = Read-ManagedNative 'development.profiles' @{} 'managed-profile'
        if ($WithInstalledPreviewToolchain) {
            $current = @($policy.profiles | Where-Object { $_.name -ceq 'creator' })
            if ($current.Count -ne 1 -or $current[0].fingerprint -cne $full[0].fingerprint -or !$current[0].publish) {
                throw 'The managed preview changed the installed Native AOT profile.'
            }
        } else {
            $profiles = @($policy.profiles | Where-Object { $_.name -ceq 'creator' -and $_.precompiled_only })
            $denial = Read-ManagedNative 'development.compile' @{
                request_id = [guid]::NewGuid().ToString('N'); executable = $sdk
                project = $projectFile; output = (Join-Path $run 'denied-compile')
            } 'managed-legacy-compile-refused' -ExpectError
            if ($profiles.Count -ne 1 -or $denial.code -ne -32004 -or (Test-Path -LiteralPath (Join-Path $run 'denied-compile'))) {
                throw 'The agent preview changed the native profile authority.'
            }
        }

        if ($WithInstalledPreviewToolchain -and !$WithDevelopmentPreviewExport) {
            Close-Owner
            $report.checks.managed_preview.editor_exit = $owner.ExitCode
            return
        }

        Invoke-Control 'Play C# preview'
        $null = Wait-For 'a presented managed frame' {
            $status = Find-ControlId 'preview-status'
            $status -and $status.Current.Name -like 'C# development preview.*'
        } 45
        $presented = Read-ManagedNative 'desktop.inspect' @{} 'managed-presented'
        if ($presented.views.game.frames_presented -lt 1) { throw 'Native playback reported no presented frames.' }
        $beforePause = Read-ManagedNative 'desktop.play.inspect' @{} 'managed-before-pause'
        $null = Read-ManagedNative 'desktop.play.pause' @{session_id = $beforePause.session_id} 'managed-pause'
        $paused = Read-ManagedNative 'desktop.play.inspect' @{} 'managed-paused'
        $runtime = Read-ManagedNative 'runtime.gameplay.inspect' @{
            session_id = $paused.session_id; tick = $paused.tick; include_schema = $true
        } 'managed-native-b'
        if ($runtime.module.backend -cne 'coreclr' -or $runtime.module.assembly_sha256 -cne $b.assembly_sha256 -or
            $runtime.module.values.Uses -ne 43) { throw 'Native playback did not load build B and initialize its state.' }
        $report.checks.managed_preview.native = $runtime
        $report.checks.managed_preview.presented_frames = $presented.views.game.frames_presented
        Invoke-Control 'Stop preview'
        if ($WithDevelopmentPreviewExport) {
            $development = Export-TestDevelopmentPreview $b
        }
        Close-Owner
        $report.checks.managed_preview.editor_exit = $owner.ExitCode
        if ($WithDevelopmentPreviewExport) {
            Exercise-DevelopmentRecipient $development $b
        }
    }
    finally {
        if ($owner -and !$owner.HasExited) {
            if ($window) { $null = [CreatorTestWindow]::PostMessage([IntPtr]$window.Current.NativeWindowHandle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) }
            if (!$window -or !$owner.WaitForExit(15000)) {
                $report.forced_cleanup = $true
                Stop-Process -Id $owner.Id
            }
        }
    }
}

function Export-TestDevelopmentPreview($Built) {
    $label = 'Export C# development build'
    $null = Wait-For $label { Find-Control $label -Enabled } 20
    $sourceBytes = [IO.File]::ReadAllBytes($source)
    try {
        [IO.File]::AppendAllText($source, [Environment]::NewLine + '// External edit after the preview')
        if ((Inspect-Project).revision -ne $Built.revision) { throw 'The C# edit changed the scene revision.' }
        Invoke-Control $label
        $null = Wait-For 'stale development export refusal' {
            $status = Find-ControlId 'preview-status'
            $status -and $status.Current.Name -like '*starter C# source changed*'
        }
        if (Get-ChildItem -LiteralPath $projects -Directory -Filter '* - C# Development Build *') {
            throw 'Creator published a folder for stale source.'
        }
    }
    finally { [IO.File]::WriteAllBytes($source, $sourceBytes) }

    Invoke-Control $label
    $null = Wait-For 'the tested development export' {
        $status = Find-ControlId 'preview-status'
        $status -and $status.Current.Name -like 'C# development build saved.*'
    } 45
    $folders = @(Get-ChildItem -LiteralPath $projects -Directory -Filter '* - C# Development Build *')
    if ($folders.Count -ne 1) { throw 'Expected exactly one development export.' }
    $folder = $folders[0].FullName
    $metadata = Get-Content -LiteralPath (Join-Path $folder 'development-preview.json') -Raw | ConvertFrom-Json
    $game = Join-Path $folder 'Game\game.json'
    if ($metadata.assembly_sha256 -cne $Built.assembly_sha256 -or
        $metadata.source_manifest_sha256 -cne $Built.manifest_sha256 -or
        $metadata.source_world_sha256 -cne $Built.world_sha256 -or $metadata.project_id -cne $Built.project_id -or
        $metadata.revision -ne $Built.revision -or
        $metadata.scene_bundle_sha256 -cne (Get-FileHash -LiteralPath $game).Hash.ToLowerInvariant() -or
        $metadata.assembly_sha256 -cne (Get-FileHash -LiteralPath (Join-Path $folder 'Managed\ProjectGameplay.dll')).Hash.ToLowerInvariant()) {
        throw 'The exported folder did not bind the tested assembly and scene.'
    }
    $report.checks.managed_preview.development_export = [ordered]@{ stale_refused = $true; metadata = $metadata }
    return $folder
}

function Exercise-DevelopmentRecipient($Development, $Built) {
    $receiving = (New-Item -ItemType Directory -Path (Join-Path $run 'receiving folder')).FullName
    $relocated = Join-Path $receiving 'Portable CSharp Game'
    Move-Item -LiteralPath $Development -Destination $relocated
    Move-Item -LiteralPath (Split-Path -Parent $manifest) -Destination (Join-Path $run 'unavailable authored project')
    Move-Item -LiteralPath $stage -Destination (Join-Path $run 'unavailable Creator package')
    if ((Test-Path -LiteralPath $manifest) -or (Test-Path -LiteralPath $stage)) {
        throw 'A build-time path is still available to the recipient.'
    }
    $working = (New-Item -ItemType Directory -Path (Join-Path $run 'separate working directory')).FullName
    $replay = Join-Path $run 'recipient replay.json'
    '[{"ticks":1,"use":true},{"ticks":14,"move":[0,1]},{"ticks":1,"use":true}]' |
        Set-Content -LiteralPath $replay -Encoding ASCII
    $launcher = Join-Path $relocated 'Play.cmd'
    $runtimeRoot = Split-Path -Parent $sdk
    $launches = @()
    foreach ($attempt in @('first', 'restart')) {
        $playReport = Join-Path $run "recipient-$attempt.json"
        $start = [Diagnostics.ProcessStartInfo]::new("$env:SystemRoot\System32\cmd.exe")
        $start.Arguments = ('/d /s /c ""{0}" -Replay "{1}" -Report "{2}""' -f $launcher, $replay, $playReport)
        $start.WorkingDirectory = $working
        $start.UseShellExecute = $false
        $start.RedirectStandardInput = $true
        $start.RedirectStandardOutput = $true
        $start.RedirectStandardError = $true
        $start.EnvironmentVariables['PATH'] = "$env:SystemRoot\System32;$env:SystemRoot"
        $start.EnvironmentVariables['DOTNET_ROOT_X64'] = $runtimeRoot
        $start.EnvironmentVariables['DOTNET_ROOT'] = $runtimeRoot
        $player = [Diagnostics.Process]::Start($start)
        try {
            $player.StandardInput.Close()
            $stdout = $player.StandardOutput.ReadToEndAsync()
            $stderr = $player.StandardError.ReadToEndAsync()
            if (!$player.WaitForExit(90000)) {
                $report.checks.managed_preview.development_export.forced_recipient_cleanup = $true
                & "$env:SystemRoot\System32\taskkill.exe" /PID $player.Id /T /F |
                    Set-Content -LiteralPath (Join-Path $run "recipient-$attempt.cleanup.txt")
                throw "The relocated player did not exit for $attempt."
            }
            $stdout.GetAwaiter().GetResult() | Set-Content -LiteralPath (Join-Path $run "recipient-$attempt.stdout.txt")
            $stderr.GetAwaiter().GetResult() | Set-Content -LiteralPath (Join-Path $run "recipient-$attempt.stderr.txt")
            if ($player.ExitCode -ne 0) { throw "The relocated player exited $($player.ExitCode) for $attempt." }
        }
        finally { $player.Dispose() }
        $landed = Get-Content -LiteralPath $playReport -Raw | ConvertFrom-Json
        $metadata = $report.checks.managed_preview.development_export.metadata
        if ($landed.native_exit -ne 0 -or !$landed.play.success -or $landed.play.frames_presented -lt 1 -or
            $landed.play.tick -ne 16 -or $landed.play.stop_reason -cne 'replay_complete' -or
            $landed.assembly_sha256 -cne $Built.assembly_sha256 -or $landed.scene_bundle_sha256 -cne $metadata.scene_bundle_sha256 -or
            $landed.initial_values.Uses -ne 43 -or $landed.observed_values.Uses -ne 45) {
            throw "Unexpected relocated C# outcome for $attempt."
        }
        $launches += $landed
    }
    $report.checks.managed_preview.development_export.relocated = $true
    $report.checks.managed_preview.development_export.launches = $launches
}
