<#
.SYNOPSIS Watches workspace changes and triggers safe auto-sync.
.DESCRIPTION
This script observes file changes in the repository and triggers the auto-sync script after a short debounce.
It does not proceed if a merge or conflict is already present.
#>

param(
    [int]$DebounceSeconds = 3
)

function Get-RepoRoot {
    return Resolve-Path "$PSScriptRoot\.."
}

function Is-MergeInProgress {
    $mergeFiles = @('.git/MERGE_HEAD', '.git/MERGE_MSG', '.git/MERGE_MODE')
    return $mergeFiles | Where-Object { Test-Path $_ } | Measure-Object | Select-Object -ExpandProperty Count
}

function Start-FileWatcher {
    param([string]$path)

    $filter = '*.*'
    $watcher = New-Object System.IO.FileSystemWatcher
    $watcher.Path = $path
    $watcher.Filter = $filter
    $watcher.IncludeSubdirectories = $true
    $watcher.EnableRaisingEvents = $true
    $watcher.NotifyFilter = [System.IO.NotifyFilters]'FileName, LastWrite, Size'

    $excludedPatterns = @('.git', '.venv', 'venv', 'node_modules', 'build', 'dist', '.pytest_cache')

    $debounceTimer = $null
    $syncRequested = $false

    Register-ObjectEvent $watcher Changed -SourceIdentifier FileChanged -Action {
        $fullPath = $Event.SourceEventArgs.FullPath
        if ($excludedPatterns | ForEach-Object { $fullPath -like "*$_*" }) { return }
        $syncRequested = $true
        if ($debounceTimer -ne $null) {
            $debounceTimer.Stop()
        }
        $debounceTimer = New-Object System.Timers.Timer($DebounceSeconds * 1000)
        $debounceTimer.AutoReset = $false
        $debounceTimer.Add_Elapsed({
            if ($syncRequested) {
                $syncRequested = $false
                & "$PSScriptRoot\\git-sync.ps1" -Auto
            }
        })
        $debounceTimer.Start()
    }

    Register-ObjectEvent $watcher Created -SourceIdentifier FileCreated -Action {
        $fullPath = $Event.SourceEventArgs.FullPath
        if ($excludedPatterns | ForEach-Object { $fullPath -like "*$_*" }) { return }
        $syncRequested = $true
        if ($debounceTimer -ne $null) {
            $debounceTimer.Stop()
        }
        $debounceTimer = New-Object System.Timers.Timer($DebounceSeconds * 1000)
        $debounceTimer.AutoReset = $false
        $debounceTimer.Add_Elapsed({
            if ($syncRequested) {
                $syncRequested = $false
                & "$PSScriptRoot\\git-sync.ps1" -Auto
            }
        })
        $debounceTimer.Start()
    }

    Write-Host "Git save watcher started. Press Ctrl+C to stop."
    while ($true) {
        Start-Sleep -Seconds 1
        if (Is-MergeInProgress) {
            Write-Host "Merge or conflict detected; watcher will stop. Resolve manually before restarting."
            break
        }
    }
}

Set-Location (Get-RepoRoot)
Start-FileWatcher -path (Get-Location).Path
