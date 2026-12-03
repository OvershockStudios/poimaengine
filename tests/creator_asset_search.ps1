# SPDX-License-Identifier: Apache-2.0
# Run with the Creator and native CLI from the same engine source.
param(
    [Parameter(Mandatory=$true)][string]$Editor,
    [Parameter(Mandatory=$true)][string]$Output,
    [ValidateRange(0,4096)][int]$StressEntries = 0
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Drawing
Add-Type @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
public static class AssetSearchTestWindow {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool PostMessage(IntPtr window, uint message, IntPtr wparam, IntPtr lparam);
    private delegate bool WindowCallback(IntPtr window, IntPtr context);
    [DllImport("user32.dll", SetLastError = true)]
    private static extern IntPtr SendMessageTimeout(IntPtr window, uint message, IntPtr wparam, IntPtr lparam,
        uint flags, uint timeout, out UIntPtr result);
    public static bool PumpResponds(IntPtr window) {
        UIntPtr result;
        return SendMessageTimeout(window, 0, IntPtr.Zero, IntPtr.Zero, 2, 1000, out result) != IntPtr.Zero;
    }
    [DllImport("user32.dll")] private static extern bool EnumWindows(WindowCallback callback, IntPtr context);
    [DllImport("user32.dll")] private static extern IntPtr GetWindow(IntPtr window, uint command);
    [DllImport("user32.dll")] private static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)]
    private static extern int GetWindowText(IntPtr window, StringBuilder text, int capacity);

    [DllImport("kernel32.dll", SetLastError=true)] private static extern IntPtr OpenThread(uint access, bool inherit, int tid);
    [DllImport("kernel32.dll")] private static extern uint GetProcessIdOfThread(IntPtr thread);
    [DllImport("kernel32.dll", SetLastError=true)] private static extern uint SuspendThread(IntPtr thread);
    [DllImport("kernel32.dll", SetLastError=true)] private static extern uint ResumeThread(IntPtr thread);
    [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr handle);

    public static IntPtr[] HoldChild(Process child) {
        var held = new List<IntPtr>();
        try {
            foreach (ProcessThread info in child.Threads) {
                var thread = OpenThread(0x0002 | 0x0800, false, info.Id);
                if (thread == IntPtr.Zero || GetProcessIdOfThread(thread) != child.Id || SuspendThread(thread) == uint.MaxValue) {
                    if (thread != IntPtr.Zero) CloseHandle(thread);
                    throw new InvalidOperationException("The owned catalog thread exited before it could be held.");
                }
                held.Add(thread);
            }
            if (held.Count == 0 || child.HasExited) throw new InvalidOperationException("No live catalog thread was held.");
            return held.ToArray();
        } catch {
            ReleaseChild(held.ToArray());
            throw;
        }
    }

    public static void ReleaseChild(IntPtr[] held) {
        foreach (var thread in held) {
            ResumeThread(thread);
            CloseHandle(thread);
        }
    }

    public static IntPtr FindDialog(IntPtr parent, string title) {
        IntPtr match = IntPtr.Zero;
        EnumWindows((window, _) => {
            if (GetWindow(window, 4) != parent || !IsWindowVisible(window)) return true;
            var text = new StringBuilder(256);
            GetWindowText(window, text, text.Capacity);
            if (text.ToString() != title) return true;
            match = window;
            return false;
        }, IntPtr.Zero);
        return match;
    }
}
'@

$root = [IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $root) { throw 'Use an unused output folder.' }
New-Item -ItemType Directory -Path $root | Out-Null
$root = (Resolve-Path -LiteralPath $root).Path
$cli = Join-Path (Split-Path -Parent $Editor) 'poima.exe'
$project = & $cli project create (Join-Path $root 'project') --name 'Asset Search Contract' | ConvertFrom-Json
if ($LASTEXITCODE -or $project.status -cne 'ok') { throw 'Native project creation failed.' }
$manifest = $project.result.manifest
function Invoke-AssetRpc([string]$Method, $Arguments) {
    $request = @{ jsonrpc='2.0'; id=1; method=$Method; params=$Arguments } | ConvertTo-Json -Depth 8 -Compress
    $reply = $request | & $cli world --project $manifest | ConvertFrom-Json
    if ($LASTEXITCODE -or $reply.error) { throw "$Method failed: $($reply.error.message)" }
    return $reply.result
}
$sources = New-Item -ItemType Directory -Path (Join-Path $root 'images')
$ids = for ($i = 0; $i -lt 67; ++$i) {
    $file = Join-Path $sources.FullName "$i.png"
    $bitmap = New-Object Drawing.Bitmap 1,1
    try {
        $bitmap.SetPixel(0,0,[Drawing.Color]::FromArgb(255,$i,32,64))
        $bitmap.Save($file,[Drawing.Imaging.ImageFormat]::Png)
    } finally { $bitmap.Dispose() }
    (Invoke-AssetRpc 'asset.image.import' @{ source=$file; color_space='srgb' }).asset
}
$ids = @($ids | Sort-Object)
if (@($ids | Select-Object -Unique).Count -ne 67) { throw 'The native imports lost asset identity.' }
for ($i = 0; $i -lt 66; ++$i) {
    $label = if ($i -eq 64) { 'Shelf Zulu' } elseif ($i -eq 65) { 'Other photo' } else { 'Shelf duplicate' }
    $null = Invoke-AssetRpc 'asset.label' @{ asset=$ids[$i]; kind='image'; label=$label }
}
$page = Invoke-AssetRpc 'asset.catalog' @{ name='shelf' }
if ($page.entries.Count -ne 64 -or $page.next_after -cne "$($ids[63]).pimage") { throw 'Native first search page differed.' }
$tail = Invoke-AssetRpc 'asset.catalog' @{ name='shelf'; after=$page.next_after }
if ($tail.entries.Count -ne 1 -or $tail.entries[0].asset -cne $ids[64] -or $null -ne $tail.next_after) {
    throw 'Native continuation did not reach the tail asset.'
}

$scope = Join-Path $root 'home'
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $bytes = [Text.Encoding]::UTF8.GetBytes($scope.ToUpperInvariant())
    $key = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()
} finally { $sha.Dispose() }
$recent = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) "Poima\Creator\Recent-v1\$key.json"
if (Test-Path -LiteralPath $recent) { throw 'The test recent-project scope is already occupied.' }
$owner = $null
$dialog = $null
$report = [ordered]@{ passed=$false; native_matches=65; native_tail=$ids[64] }
$names = [Windows.Automation.AutomationElement]::NameProperty
function Find-AssetControl($container,$name) {
    return $container.FindFirst([Windows.Automation.TreeScope]::Descendants,
        [Windows.Automation.PropertyCondition]::new($names,$name))
}
function Wait-AssetCondition($description,[scriptblock]$probe) {
    $clock = [Diagnostics.Stopwatch]::StartNew()
    while ($clock.Elapsed.TotalSeconds -lt 30 -and !$owner.HasExited) {
        $found = & $probe
        if ($found) { return $found }
        Start-Sleep -Milliseconds 100
    }
    throw "Timed out waiting for $description."
}
function Find-AssetWindow($title) {
    $condition = [Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::ProcessIdProperty,$owner.Id)
    return [Windows.Automation.AutomationElement]::RootElement.FindAll(
        [Windows.Automation.TreeScope]::Children,$condition) | Where-Object { $_.Current.Name -like $title } | Select-Object -First 1
}
function Find-CatalogChild {
    $child = Get-CimInstance -ClassName Win32_Process -Filter "ParentProcessId=$($owner.Id) AND Name='poima.exe'" |
        Where-Object { $_.CommandLine -match '\basset-catalog\b' } | Select-Object -First 1
    if ($child) {
        try {
            $active = [Diagnostics.Process]::GetProcessById($child.ProcessId)
            $null = $active.Handle
            if (!$active.HasExited) { return $active }
            $active.Dispose()
        } catch [ArgumentException] { } catch [InvalidOperationException] { }
    }
}
function Invoke-AssetButton($control) {
    $control.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
}
function Open-AssetDialog {
    $imports = Wait-AssetCondition 'the import window action' { Find-AssetControl $window ('Import assets' + [char]0x2026) }
    Invoke-AssetButton $imports
    $dialogHandle = Wait-AssetCondition 'the owned asset window' {
        $handle = [AssetSearchTestWindow]::FindDialog($creatorHandle, 'Import assets')
        if ($handle -ne [IntPtr]::Zero) { $handle }
    }
    $assetDialog = [Windows.Automation.AutomationElement]::FromHandle($dialogHandle)
    $null = Wait-AssetCondition 'the unfiltered initial catalog' {
        Find-AssetControl $assetDialog 'Load more'
    }
    return $assetDialog
}
try {
    # Use a unique Home scope so the direct launch creates no entry in the user's default list.
    $owner = Start-Process -FilePath $Editor -ArgumentList "--creator `"$manifest`" --projects `"$scope`" --software-ui" -PassThru `
        -RedirectStandardOutput (Join-Path $root 'creator.stdout') -RedirectStandardError (Join-Path $root 'creator.stderr')
    $null = $owner.Handle
    $window = Wait-AssetCondition 'Creator' { Find-AssetWindow 'Asset Search Contract*Poima Creator' }
    $creatorHandle = [IntPtr]$window.Current.NativeWindowHandle
    $dialog = Open-AssetDialog
    $search = Wait-AssetCondition 'the native search text box' { Find-AssetControl $dialog 'Search assets by name' }
    $value = $search.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern)
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $value.SetValue('SHELF')
    $report.initial_input_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
    $more = Wait-AssetCondition 'the filtered continuation' {
        $button = Find-AssetControl $dialog 'Load more'
        if ($button -and $button.Current.IsEnabled) { $button }
    }
    if (Find-AssetControl $dialog 'Shelf Zulu (image)') { throw 'The tail was made visible before continuing.' }
    Invoke-AssetButton $more
    $null = Wait-AssetCondition 'the last filtered page' {
        $button = Find-AssetControl $dialog ('Choose files' + [char]0x2026)
        $button -and $button.Current.IsEnabled -and !(Find-AssetControl $dialog 'Load more')
    }
    $value.SetValue('Shelf Zulu')
    $match = Wait-AssetCondition 'the sole matching image' { Find-AssetControl $dialog 'Shelf Zulu (image)' }
    if ($match.Current.HelpText -cne $ids[64]) { throw 'The visible label did not preserve its cooked asset identity.' }
    $value.SetValue('no matching name')
    $null = Wait-AssetCondition 'an empty name result' { Find-AssetControl $dialog 'No assets match this name.' }
    if ((Find-AssetControl $dialog 'Shelf Zulu (image)') -or (Find-AssetControl $dialog 'Load more')) {
        throw 'The empty query left stale rows or a stale cursor.'
    }
    $value.SetValue('other')
    $value.SetValue('Shelf Zulu')
    $match = Wait-AssetCondition 'the latest query after rapid changes' { Find-AssetControl $dialog 'Shelf Zulu (image)' }
    if ($match.Current.HelpText -cne $ids[64] -or (Find-AssetControl $dialog 'Other photo (image)')) {
        throw 'A previous search response replaced the current query.'
    }
    $value.SetValue('')
    $null = Wait-AssetCondition 'the unfiltered continuation' { Find-AssetControl $dialog 'Load more' }
    $value.SetValue('Shelf Zulu')
    $match = Wait-AssetCondition 'the image selected from search' { Find-AssetControl $dialog 'Shelf Zulu (image)' }
    $match.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select()
    Invoke-AssetButton (Find-AssetControl $dialog 'Add to chat draft')
    $null = Wait-AssetCondition 'the chosen cooked asset in the Creator draft' {
        $prompt = Find-AssetControl $window 'Agent prompt'
        $prompt -and $prompt.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).Current.Value.Contains($ids[64])
    }
    $report.draft_asset = $ids[64]
    $dialog = Open-AssetDialog
    $search = Wait-AssetCondition 'the reopened catalog search' { Find-AssetControl $dialog 'Search assets by name' }
    $value = $search.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern)
    if ($StressEntries -gt 0) {
        # Only these stress candidates use stand-in package filenames. All
        # visible matching images above were imported by the native engine.
        $store = Join-Path (Split-Path -Parent $manifest) 'world.json.assets'
        for ($i = 0; $i -lt $StressEntries; ++$i) {
            $candidate = Join-Path $store ($i.ToString('x64') + '.pimage')
            [IO.File]::WriteAllBytes($candidate,[byte[]]@())
            [IO.File]::WriteAllText("$candidate.label",'"Unrelated stress image"')
        }
        $null = Wait-AssetCondition 'the reopened catalog child to finish' {
            $prior = Find-CatalogChild
            if ($prior) { $prior.Dispose(); return $false }
            return $true
        }
        $value.SetValue('unmatched natural search')
        $child = Wait-AssetCondition 'a live native catalog child for the natural search' { Find-CatalogChild }
        try {
            $report.natural_query_pid = $child.Id
            $clock = [Diagnostics.Stopwatch]::StartNew()
            $value.SetValue('Shelf Zulu')
            $report.natural_replacement_input_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
            if (!$child.WaitForExit(10000)) { throw 'The replaced natural catalog reader did not exit.' }
            $report.natural_replaced_exit = $child.ExitCode
        } finally { $child.Dispose() }
        $match = Wait-AssetCondition 'the newest result after replacing a natural native query' { Find-AssetControl $dialog 'Shelf Zulu (image)' }
        if ($match.Current.HelpText -cne $ids[64]) { throw 'The newest query lost its cooked identity.' }

        $value.SetValue('unmatched controlled replacement')
        $child = Wait-AssetCondition 'a live native child for controlled replacement' { Find-CatalogChild }
        $held = $null
        try {
            $held = [AssetSearchTestWindow]::HoldChild($child)
            $report.controlled_query_pid = $child.Id
            $report.controlled_query_held_threads = $held.Count
            $clock = [Diagnostics.Stopwatch]::StartNew()
            if (![AssetSearchTestWindow]::PumpResponds([IntPtr]$dialog.Current.NativeWindowHandle)) { throw 'The UI stopped pumping messages while a reader ran.' }
            $report.held_reader_ui_pump_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
            $clock.Restart()
            $value.SetValue('Other photo')
            $report.controlled_replacement_input_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
            if (!$child.WaitForExit(10000) -or $child.ExitCode -eq 0) { throw 'The held catalog reader was not cancelled.' }
            $report.controlled_replaced_exit = $child.ExitCode
            $report.controlled_replaced_retirement_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
        } finally {
            if ($held) { [AssetSearchTestWindow]::ReleaseChild($held) }
            $child.Dispose()
        }
        $match = Wait-AssetCondition 'the newest result after retiring a held native query' { Find-AssetControl $dialog 'Other photo (image)' }
        if ($match.Current.HelpText -cne $ids[65]) { throw 'The replacement query lost its cooked identity.' }

        $value.SetValue('unmatched search before closing')
        $child = Wait-AssetCondition 'a live native child before closing the dialog' { Find-CatalogChild }
        $held = $null
        try {
            $held = [AssetSearchTestWindow]::HoldChild($child)
            $report.close_query_pid = $child.Id
            $clock = [Diagnostics.Stopwatch]::StartNew()
            Invoke-AssetButton (Find-AssetControl $dialog 'Done')
            $report.close_input_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
            if (!$child.WaitForExit(10000) -or $child.ExitCode -eq 0) { throw 'The asset window left an active native query.' }
            $report.closed_native_exit = $child.ExitCode
            $report.close_retirement_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
        } finally {
            if ($held) { [AssetSearchTestWindow]::ReleaseChild($held) }
            $child.Dispose()
        }
    } else {
        $clock = [Diagnostics.Stopwatch]::StartNew()
        Invoke-AssetButton (Find-AssetControl $dialog 'Done')
        $report.idle_close_input_ms = [Math]::Round($clock.Elapsed.TotalMilliseconds,1)
    }
    $null = Wait-AssetCondition 'return to Creator after closing the asset dialog' {
        [AssetSearchTestWindow]::FindDialog($creatorHandle, 'Import assets') -eq [IntPtr]::Zero
    }
    if (![AssetSearchTestWindow]::PostMessage($creatorHandle,0x0010,[IntPtr]::Zero,[IntPtr]::Zero) -or
        !$owner.WaitForExit(20000) -or $owner.ExitCode -ne 0) { throw 'Creator did not close naturally.' }
    $report.passed = $true
}
catch {
    $report.error = $_.ToString()
    if ($dialog) {
        try {
            $matchStatus = $dialog.FindFirst([Windows.Automation.TreeScope]::Descendants,
                [Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::AutomationIdProperty,'creator-import-status'))
            if ($matchStatus) { $report.dialog_status = $matchStatus.Current.Name }
            if ($value) { $report.search_value = $value.Current.Value }
        } catch { $report.diagnostic_error = $_.ToString() }
    }
    throw
}
finally {
    if ($owner -and !$owner.HasExited) {
        $report.forced_cleanup = $true
        $owner.Kill()
        $owner.WaitForExit()
    }
    if (Test-Path -LiteralPath $recent -PathType Leaf) { Remove-Item -LiteralPath $recent }
    $report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'report.json') -Encoding UTF8
}
