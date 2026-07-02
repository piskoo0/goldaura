<#
.SYNOPSIS Safe Git sync utilities for project synchronization.
.DESCRIPTION
This script performs safe Git operations for startup pulls and automatic commit / push workflows.
It uses fast-forward-only pulls, builds an auto-commit message from changed files, and stops if a non-fast-forward merge is required.
#>

param(
    [switch]$Startup,
    [switch]$Auto,
    [switch]$NoPush
)

function Get-RepoRoot {
    return Resolve-Path "$PSScriptRoot\.."
}

function Throw-If-NoRepo {
    if (-not (Test-Path .git)) {
        throw "This folder is not a Git repository. Run `git init` in the project root first."
    }
}

function Get-StatusSummary {
    param([string[]]$Lines)

    $counts = @{ added=0; modified=0; deleted=0; renamed=0; untracked=0 }
    foreach ($line in $Lines) {
        $trimmed = $line.Trim()
        switch -regex ($trimmed) {
            '^\?\?' { $counts.untracked++ }
            '^A[ M]? ' { $counts.added++ }
            '^M[ M]? ' { $counts.modified++ }
            '^ D|^D ' { $counts.deleted++ }
            '^R ' { $counts.renamed++ }
            '^C ' { $counts.modified++ }
            default { if ($trimmed) { $counts.modified++ } }
        }
    }

    $parts = @()
    if ($counts.untracked) { $parts += "$($counts.untracked) untracked" }
    if ($counts.added) { $parts += "$($counts.added) added" }
    if ($counts.renamed) { $parts += "$($counts.renamed) renamed" }
    if ($counts.modified) { $parts += "$($counts.modified) modified" }
    if ($counts.deleted) { $parts += "$($counts.deleted) deleted" }

    if ($parts.Count -eq 0) {
        return 'no changes'
    }
    return [string]::Join(', ', $parts)
}

function Safe-FetchPull {
    Write-Host "Fetching origin..."
    git fetch origin
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to fetch origin. Manual intervention required."
    }

    Write-Host "Pulling latest changes with fast-forward only..."
    $pullOutput = git pull --ff-only 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "git pull --ff-only failed. Manual intervention required.`n$pullOutput"
    }
    Write-Host "Startup pull completed successfully."
}

function Safe-AutoCommitPush {
    $statusLines = git status --short | Where-Object { $_.Trim() -ne '' }
    if (-not $statusLines) {
        Write-Host "No local changes to commit."
        return
    }

    $summary = Get-StatusSummary -Lines $statusLines
    Write-Host "Preparing auto-commit: $summary"

    git add -A
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to stage changes. Manual review required."
    }

    $hasStaged = git diff --cached --quiet; $stagedExit = $LASTEXITCODE
    if ($stagedExit -eq 0) {
        Write-Host "No staged changes after git add. Nothing to commit."
        return
    }
    if ($stagedExit -ne 1) {
        throw "Unexpected git diff exit code $stagedExit. Manual review required."
    }

    $commitMessage = "Auto-sync: $summary"
    git commit -m $commitMessage
    if ($LASTEXITCODE -ne 0) {
        throw "Commit failed. Manual review required."
    }
    Write-Host "Committed changes: $commitMessage"

    Safe-FetchPull

    if (-not $NoPush) {
        Write-Host "Pushing committed changes to origin..."
        $pushOutput = git push origin HEAD 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "git push failed. Manual intervention required.`n$pushOutput"
        }
        Write-Host "Push completed successfully."
    }
}

Set-Location (Get-RepoRoot)
Throw-If-NoRepo

if ($Startup) {
    Safe-FetchPull
}

if ($Auto) {
    Safe-AutoCommitPush
}

if (-not $Startup -and -not $Auto) {
    Write-Host "Usage: .\git-sync.ps1 -Startup | -Auto"
    Write-Host "  -Startup : perform a fast-forward-only git pull"
    Write-Host "  -Auto    : commit staged changes and push them safely"
    exit 1
}
