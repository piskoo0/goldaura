<#
.SYNOPSIS Continuous auto-sync loop for Git push at regular intervals.
.DESCRIPTION
This script watches the repository and performs an automatic safe commit and push every 5 minutes.
It will not continue if a merge or conflict state is detected.
#>

param(
    [int]$IntervalSeconds = 300
)

function Get-RepoRoot {
    return Resolve-Path "$PSScriptRoot\.."
}

function Is-RepoClean {
    return (git status --porcelain) -eq ''
}

function Is-MergeInProgress {
    $mergeFiles = @('.git/MERGE_HEAD', '.git/MERGE_MSG', '.git/MERGE_MODE')
    return $mergeFiles | Where-Object { Test-Path $_ } | Measure-Object | Select-Object -ExpandProperty Count
}

function Safe-AutoSync {
    $repoRoot = Get-RepoRoot
    Set-Location $repoRoot

    if (Is-MergeInProgress) {
        Write-Host "Merge in progress or conflicts detected. Stopping auto-sync. Manual resolution required."
        return $false
    }

    $statusLines = git status --short | Where-Object { $_.Trim() -ne '' }
    if (-not $statusLines) {
        Write-Host "No local changes. Sleeping for $IntervalSeconds seconds..."
        return $true
    }

    try {
        Write-Host "Auto-sync detected changes. Running safe commit and push..."
        & "$PSScriptRoot\git-sync.ps1" -Auto
        return $true
    } catch {
        Write-Host "Auto-sync failed: $_"
        return $false
    }
}

Write-Host "Starting Git auto-sync loop (interval: $IntervalSeconds seconds). Ctrl+C to stop."
while ($true) {
    $result = Safe-AutoSync
    if (-not $result) {
        Write-Host "Auto-sync cycle stopped due to an error or conflict. Manual intervention required."
        break
    }
    Start-Sleep -Seconds $IntervalSeconds
}
