# SPDX-License-Identifier: Apache-2.0
# Exercise the real harness's timeout and status rules without opening a window.
$ErrorActionPreference = 'Stop'
$path = Join-Path $PSScriptRoot 'creator_workspace.ps1'
$tokens = $null
$parseErrors = $null
$tree = [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count -ne 0) { throw 'Creator workspace harness did not parse.' }

foreach ($name in @('Wait-For', 'Get-CreatorHomeStatusLabels', 'Get-CreatorHomeStatusCode')) {
    $node = $tree.Find({
        param($entry)
        $entry -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $entry.Name -ceq $name
    }, $false)
    if (!$node) { throw "Missing harness function $name." }
    . ([scriptblock]::Create($node.Extent.Text))
}

$progress = 'Checking gameplay build tools' + [char]0x2026
$hardlink = 'Authoring pack files cannot be hardlinked.'
$private = 'Could not open C:\Users\PrivateAccount\My Projects\example.poimaproject'
foreach ($case in @(
    @{ text = $progress; code = 'checking_build_tools' },
    @{ text = $hardlink; code = 'authoring_pack_hardlinked' },
    @{ text = $private; code = 'unclassified_status' },
    @{ text = "$hardlink $private"; code = 'unclassified_status' },
    @{ text = ''; code = 'no_visible_status' }
)) {
    if ((Get-CreatorHomeStatusCode $case.text) -cne $case.code) { throw 'Wrong allowlisted status code.' }
}

$owner = [pscustomobject]@{ HasExited = $false }
$invoked = [pscustomobject]@{ Count = 0 }
$success = Wait-For 'the creator window' { 'opened' } -TimeoutDetail {
    $invoked.Count++
    Get-CreatorHomeStatusCode $progress
}
if ($success -cne 'opened' -or $invoked.Count -ne 0) { throw 'A successful handoff consulted timeout status.' }

function Read-Timeout([string]$Text) {
    try {
        Wait-For 'the creator window' { $null } -Timeout 0 -TimeoutDetail {
            $invoked.Count++
            Get-CreatorHomeStatusCode $Text
        }
    } catch {
        return $_.Exception.Message
    }
    throw 'A timed-out handoff passed.'
}
$failure = Read-Timeout $hardlink
if ($failure -cne 'Timed out waiting for the creator window. Home status: authoring_pack_hardlinked.') {
    throw 'Missing hardlinked-pack failure diagnostic.'
}
$failure = Read-Timeout $private
if ($failure -cne 'Timed out waiting for the creator window. Home status: unclassified_status.') {
    throw 'Timeout leaked unclassified UI text.'
}
$failure = Read-Timeout $progress
if ($failure -cne 'Timed out waiting for the creator window. Home status: checking_build_tools.' -or
    $invoked.Count -ne 3) {
    throw 'The timeout failed to distinguish progress from a classified error.'
}
Write-Output 'Creator Home status classification, redaction and timeout handling passed.'
