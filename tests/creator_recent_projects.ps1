# SPDX-License-Identifier: Apache-2.0
# Exercise Home and Creator using an isolated projects root. No file picker or renderer.
param(
    [Parameter(Mandatory = $true)][string]$Editor,
    [Parameter(Mandatory = $true)][string]$Output,
    [string]$BaselineEditor,
    [switch]$DirectStartup
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class RecentProjectWindow {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool PostMessage(IntPtr window, uint message, IntPtr wparam, IntPtr lparam);
}
'@

$outputPath = [IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $outputPath) { throw 'Use an unused output folder.' }
$projects = Join-Path $outputPath 'home'
New-Item -ItemType Directory -Path $projects | Out-Null
$cli = Join-Path (Split-Path -Parent $Editor) 'poima.exe'
function New-TestProject($Path, $Name) {
    $reply = & $cli project create $Path --name $Name | ConvertFrom-Json
    if ($LASTEXITCODE -or $reply.status -cne 'ok') { throw 'Native project creation failed.' }
    return (& $cli project inspect $reply.result.manifest | ConvertFrom-Json).result
}
$local = New-TestProject (Join-Path $projects 'Nearby') 'Nearby'
$external = New-TestProject (Join-Path $outputPath 'External') 'Outside Home'
$keyBytes = [Text.Encoding]::UTF8.GetBytes($projects.ToUpperInvariant())
$sha = [Security.Cryptography.SHA256]::Create()
try { $key = [BitConverter]::ToString($sha.ComputeHash($keyBytes)).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose() }
$prefs = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) "Poima\Creator\Recent-v1\$key.json"
if (Test-Path -LiteralPath $prefs) { throw 'The test preference key is already occupied.' }
New-Item -ItemType Directory -Path (Split-Path -Parent $prefs) -Force | Out-Null
if (!$DirectStartup) {
    $seed = @(
        @{ Name='Missing project'; Manifest=(Join-Path $outputPath 'Missing\project.poimaproject'); ProjectId=('e' * 32) }
        @{ Name=$local.name; Manifest=$local.manifest; ProjectId=$local.project_id }
        @{ Name=$external.name; Manifest=$external.manifest; ProjectId=$external.project_id }
    ) | ConvertTo-Json -Compress
    [IO.File]::WriteAllText($prefs, $seed, (New-Object Text.UTF8Encoding($false)))
}
$editorProcess = $null
function Wait-RecentWindow($Title) {
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $condition = [Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::ProcessIdProperty, $editorProcess.Id)
    while ($clock.Elapsed.TotalSeconds -lt 35 -and !$editorProcess.HasExited) {
        foreach ($window in [Windows.Automation.AutomationElement]::RootElement.FindAll(
            [Windows.Automation.TreeScope]::Children, $condition)) {
            if ($window.Current.Name -like $Title) { return $window }
        }
        Start-Sleep -Milliseconds 100
    }
    throw "Timed out waiting for $Title."
}
function Find-RecentControl($window, $property, $value) {
    return $window.FindFirst([Windows.Automation.TreeScope]::Descendants,
        [Windows.Automation.PropertyCondition]::new($property, $value))
}
function Start-RecentEditor($path, $phase, [string]$manifest) {
    $arguments = "--projects `"$projects`" --software-ui"
    if ($manifest) { $arguments = "--creator `"$manifest`" $arguments" }
    $process = Start-Process -FilePath $path -ArgumentList $arguments -PassThru -WorkingDirectory (Split-Path -Parent $path) `
        -RedirectStandardOutput (Join-Path $outputPath "$phase.stdout") -RedirectStandardError (Join-Path $outputPath "$phase.stderr")
    $null = $process.Handle
    return $process
}
function Close-RecentWindow($window) {
    if (![RecentProjectWindow]::PostMessage([IntPtr]$window.Current.NativeWindowHandle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero)) {
        throw 'The close message could not be sent.'
    }
    if (!$editorProcess.WaitForExit(20000)) { throw 'The editor stayed open after the close message.' }
    if ($editorProcess.ExitCode -ne 0) { throw "The editor exited with $($editorProcess.ExitCode)." }
}
$byName = [Windows.Automation.AutomationElement]::NameProperty
$byId = [Windows.Automation.AutomationElement]::AutomationIdProperty
$receipt = [ordered]@{ success=$false; preference_seeded=!$DirectStartup; direct_startup=[bool]$DirectStartup }
try {
    if ($BaselineEditor) {
        $editorProcess = Start-RecentEditor $BaselineEditor 'baseline'
        $homeWindow = Wait-RecentWindow 'Poima'
        $list = Find-RecentControl $homeWindow $byName 'Local projects'
        if (!$list -or (Find-RecentControl $homeWindow $byName 'Recent and local projects')) {
            throw 'The baseline did not show the expected local-only Home control.'
        }
        $list.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern).Expand()
        $externalMatch = [Windows.Automation.AndCondition]::new(
            [Windows.Automation.PropertyCondition]::new($byName, $external.name),
            [Windows.Automation.PropertyCondition]::new(
                [Windows.Automation.AutomationElement]::ProcessIdProperty, $editorProcess.Id))
        if ([Windows.Automation.AutomationElement]::RootElement.FindFirst(
            [Windows.Automation.TreeScope]::Descendants, $externalMatch)) {
            throw 'The baseline unexpectedly exposed the external project.'
        }
        $list.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern).Collapse()
        Close-RecentWindow $homeWindow
        $receipt.baseline_local_only = $true
    }

    if ($DirectStartup) {
        $receipt.preferences_absent_before_direct_open = !(Test-Path -LiteralPath $prefs)
        if (!$receipt.preferences_absent_before_direct_open) { throw 'Direct startup needs empty preferences.' }
        $editorProcess = Start-RecentEditor $Editor 'direct' $external.manifest
        $creator = Wait-RecentWindow "$($external.name)*Poima Creator"
        Close-RecentWindow $creator
        $records = @(ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($prefs)))
        Copy-Item -LiteralPath $prefs -Destination (Join-Path $outputPath 'recent-after-direct-open.json')
        if ($records.Count -ne 1 -or $records[0].Manifest -cne $external.manifest -or
            $records[0].ProjectId -cne $external.project_id) { throw 'Direct startup did not remember the external project.' }
    }
    else {
        $editorProcess = Start-RecentEditor $Editor 'candidate'
        $homeWindow = Wait-RecentWindow 'Poima'
        $list = Find-RecentControl $homeWindow $byId 'creator-recent-projects'
        if (!$list) { throw 'The recent and local project list is missing.' }
        $list.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern).Expand()
        $itemCondition = [Windows.Automation.AndCondition]::new(
            [Windows.Automation.PropertyCondition]::new($byName, $external.name),
            [Windows.Automation.PropertyCondition]::new(
                [Windows.Automation.AutomationElement]::ProcessIdProperty, $editorProcess.Id))
        $item = $null
        $clock = [Diagnostics.Stopwatch]::StartNew()
        while (!$item -and $clock.Elapsed.TotalSeconds -lt 10) {
            $item = [Windows.Automation.AutomationElement]::RootElement.FindFirst(
                [Windows.Automation.TreeScope]::Descendants, $itemCondition)
            if (!$item) { Start-Sleep -Milliseconds 100 }
        }
        if (!$item -or (Find-RecentControl $list $byName 'Missing project')) {
            throw 'An available external project was omitted or a missing entry was shown.'
        }
        $item.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select()
        $path = Find-RecentControl $homeWindow $byId 'creator-selected-project-location'
        if (!$path -or $path.Current.Name -cne $external.manifest) { throw 'The selected location was not exposed.' }
        (Find-RecentControl $homeWindow $byName 'Open selected project').GetCurrentPattern(
            [Windows.Automation.InvokePattern]::Pattern).Invoke()
        $creator = Wait-RecentWindow "$($external.name)*Poima Creator"
        Close-RecentWindow $creator

        $records = ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($prefs))
        Copy-Item -LiteralPath $prefs -Destination (Join-Path $outputPath 'recent-after-open.json')
        if ($records.Count -ne 2 -or $records[0].Manifest -cne $external.manifest -or
            $records[0].ProjectId -cne $external.project_id) { throw 'A successful open did not update the recent list.' }
    }

    $editorProcess = Start-RecentEditor $Editor 'reopen'
    $homeWindow = Wait-RecentWindow 'Poima'
    $list = Find-RecentControl $homeWindow $byId 'creator-recent-projects'
    $path = Find-RecentControl $homeWindow $byId 'creator-selected-project-location'
    if (!$list -or !$path -or $path.Current.Name -cne $external.manifest) {
        throw 'The last opened project was not selected after restart.'
    }
    $receipt.reopened_location_matches = $true
    Close-RecentWindow $homeWindow
    $receipt.external_identity = $external.project_id
    $receipt.success = $true
}
catch {
    $receipt.error = $_.ToString()
    throw
}
finally {
    if ($editorProcess -and !$editorProcess.HasExited) {
        $receipt.forced_cleanup = $true
        $editorProcess.Kill()
        $editorProcess.WaitForExit()
    }
    if (Test-Path -LiteralPath $prefs -PathType Leaf) { Remove-Item -LiteralPath $prefs }
    $receipt | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $outputPath 'report.json') -Encoding UTF8
}
