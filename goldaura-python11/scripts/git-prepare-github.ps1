<#
.SYNOPSIS Helper to configure a GitHub remote and initial push.
.DESCRIPTION
This script prompts for a GitHub repository URL, adds it as origin, and pushes the current branch.
It is useful for preparing the repository for cross-machine sync.
#>

function Get-RepoRoot {
    return Resolve-Path "$PSScriptRoot\.."
}

Set-Location (Get-RepoRoot)

if (-not (Test-Path .git)) {
    Write-Host "No Git repository found. Run git init first."
    exit 1
}

$remoteUrl = Read-Host "Enter the GitHub remote URL (e.g. https://github.com/username/repo.git)"
if (-not $remoteUrl) {
    Write-Host "Remote URL is required."
    exit 1
}

$branch = Read-Host "Enter the branch name to push (default: main)"
if (-not $branch) { $branch = 'main' }

Write-Host "Setting origin remote to $remoteUrl"
git remote remove origin 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host "No existing origin remote to remove." }

git remote add origin $remoteUrl
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to add origin remote. Manual setup required."
    exit 1
}

git branch -M $branch
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to rename branch to $branch. Ensure the repository has at least one commit."
    exit 1
}

Write-Host "Pushing branch $branch to origin..."
git push -u origin $branch
if ($LASTEXITCODE -ne 0) {
    Write-Host "Push failed. Resolve any authentication or merge issues manually."
    exit 1
}

Write-Host "GitHub remote configured successfully."
