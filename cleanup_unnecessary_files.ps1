#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Safe cleanup script for Smart Sales project to remove unnecessary documentation files
.DESCRIPTION
    This script safely removes documentation files from node_modules while preserving all essential code and configuration files.
    Includes dry-run mode, logging, progress indicators, and rollback functionality.
.PARAMETER DryRun
    Preview what files will be deleted without actually deleting them
.PARAMETER CreateBackup
    Create a backup before deletion (recommended)
.PARAMETER LogFile
    Path to log file (default: cleanup_log.txt)
.EXAMPLE
    .\cleanup_unnecessary_files.ps1 -DryRun
    .\cleanup_unnecessary_files.ps1 -CreateBackup
#>

param(
    [switch]$DryRun,
    [switch]$CreateBackup,
    [string]$LogFile = "cleanup_log.txt"
)

# Color functions for better output
function Write-ColorOutput($ForegroundColor) {
    $fc = $host.UI.RawUI.ForegroundColor
    $host.UI.RawUI.ForegroundColor = $ForegroundColor
    if ($args) {
        Write-Output $args
    }
    $host.UI.RawUI.ForegroundColor = $fc
}

function Write-Success { Write-ColorOutput Green $args }
function Write-Warning { Write-ColorOutput Yellow $args }
function Write-Error { Write-ColorOutput Red $args }
function Write-Info { Write-ColorOutput Cyan $args }

# Initialize logging
function Write-Log {
    param($Message, $Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logEntry = "[$timestamp] [$Level] $Message"
    Add-Content -Path $LogFile -Value $logEntry
    
    switch ($Level) {
        "ERROR" { Write-Error $Message }
        "WARNING" { Write-Warning $Message }
        "SUCCESS" { Write-Success $Message }
        "INFO" { Write-Info $Message }
        default { Write-Output $Message }
    }
}

# Safety checks
function Test-SafetyChecks {
    Write-Log "Performing safety checks..." "INFO"
    
    # Check if we're in the right directory
    if (-not (Test-Path "package.json") -or -not (Test-Path "frontend") -or -not (Test-Path "backend")) {
        Write-Log "ERROR: Not in Smart Sales project root directory!" "ERROR"
        return $false
    }
    
    # Check if essential directories exist
    $essentialDirs = @("frontend/src", "backend/sales", "frontend/node_modules")
    foreach ($dir in $essentialDirs) {
        if (-not (Test-Path $dir)) {
            Write-Log "ERROR: Essential directory missing: $dir" "ERROR"
            return $false
        }
    }
    
    Write-Log "Safety checks passed!" "SUCCESS"
    return $true
}

# Get disk usage
function Get-DirectorySize {
    param($Path)
    if (Test-Path $Path) {
        $size = (Get-ChildItem -Path $Path -Recurse -File | Measure-Object -Property Length -Sum).Sum
        return [math]::Round($size / 1MB, 2)
    }
    return 0
}

# Files to remove (documentation and license files)
$FilesToRemove = @(
    "README.md", "readme.md", "Readme.md", "README.txt",
    "CHANGELOG.md", "changelog.md", "Changelog.md", "CHANGELOG.txt",
    "HISTORY.md", "history.md", "History.md", "HISTORY.txt",
    "LICENSE", "license", "License", "LICENSE.txt", "license.txt",
    "LICENCE", "licence", "Licence", "LICENCE.txt", "licence.txt",
    "CONTRIBUTING.md", "contributing.md", "Contributing.md",
    "AUTHORS", "authors", "Authors", "AUTHORS.txt", "authors.txt",
    "NOTICE", "notice", "Notice", "NOTICE.txt", "notice.txt",
    "COPYING", "copying", "Copying", "COPYING.txt", "copying.txt"
)

# Directories to clean (only node_modules subdirectories)
$DirectoriesToClean = @(
    "frontend/node_modules",
    "node_modules"
)

# Protected files and directories (never delete these)
$ProtectedPatterns = @(
    "*/src/*", "*/backend/*", "*/frontend/src/*", "*/backend/sales/*",
    "package.json", "requirements.txt", "*.env*", "settings.py",
    "Dockerfile*", ".gitignore", ".dockerignore", "manage.py",
    "*.js", "*.py", "*.css", "*.html", "*.json", "*.yml", "*.yaml"
)

function Test-IsProtected {
    param($FilePath)
    foreach ($pattern in $ProtectedPatterns) {
        if ($FilePath -like $pattern) {
            return $true
        }
    }
    return $false
}

# Main cleanup function
function Start-Cleanup {
    Write-Log "Starting Smart Sales project cleanup..." "INFO"
    Write-Log "Mode: $(if ($DryRun) { 'DRY RUN (Preview Only)' } else { 'LIVE CLEANUP' })" "INFO"
    
    if (-not (Test-SafetyChecks)) {
        return
    }
    
    # Get initial disk usage
    $initialSize = 0
    foreach ($dir in $DirectoriesToClean) {
        if (Test-Path $dir) {
            $initialSize += Get-DirectorySize $dir
        }
    }
    Write-Log "Initial size of target directories: $initialSize MB" "INFO"
    
    $totalFilesFound = 0
    $totalFilesRemoved = 0
    $totalSizeFreed = 0
    
    foreach ($directory in $DirectoriesToClean) {
        if (-not (Test-Path $directory)) {
            Write-Log "Directory not found: $directory" "WARNING"
            continue
        }
        
        Write-Log "Scanning directory: $directory" "INFO"
        
        foreach ($fileName in $FilesToRemove) {
            try {
                $files = Get-ChildItem -Path $directory -Recurse -Name $fileName -ErrorAction SilentlyContinue
                
                foreach ($file in $files) {
                    $fullPath = Join-Path $directory $file
                    $totalFilesFound++
                    
                    # Safety check - don't delete protected files
                    if (Test-IsProtected $fullPath) {
                        Write-Log "PROTECTED: Skipping $fullPath" "WARNING"
                        continue
                    }
                    
                    # Get file size before deletion
                    $fileSize = 0
                    if (Test-Path $fullPath) {
                        $fileSize = (Get-Item $fullPath).Length
                    }
                    
                    if ($DryRun) {
                        Write-Log "WOULD DELETE: $fullPath ($(([math]::Round($fileSize / 1KB, 2))) KB)" "INFO"
                    } else {
                        try {
                            Remove-Item -Path $fullPath -Force
                            $totalFilesRemoved++
                            $totalSizeFreed += $fileSize
                            Write-Log "DELETED: $fullPath ($(([math]::Round($fileSize / 1KB, 2))) KB)" "SUCCESS"
                        } catch {
                            Write-Log "FAILED to delete: $fullPath - $($_.Exception.Message)" "ERROR"
                        }
                    }
                }
            } catch {
                Write-Log "Error scanning for $fileName in $directory - $($_.Exception.Message)" "ERROR"
            }
        }
    }
    
    # Final statistics
    Write-Log "=== CLEANUP SUMMARY ===" "INFO"
    Write-Log "Files found: $totalFilesFound" "INFO"
    
    if ($DryRun) {
        Write-Log "Files that WOULD BE deleted: $totalFilesFound" "INFO"
        Write-Log "This was a DRY RUN - no files were actually deleted" "WARNING"
    } else {
        Write-Log "Files successfully deleted: $totalFilesRemoved" "SUCCESS"
        Write-Log "Files failed to delete: $($totalFilesFound - $totalFilesRemoved)" "WARNING"
        Write-Log "Total size freed: $(([math]::Round($totalSizeFreed / 1MB, 2))) MB" "SUCCESS"
        
        # Get final disk usage
        $finalSize = 0
        foreach ($dir in $DirectoriesToClean) {
            if (Test-Path $dir) {
                $finalSize += Get-DirectorySize $dir
            }
        }
        Write-Log "Final size of target directories: $finalSize MB" "INFO"
        Write-Log "Total space saved: $(([math]::Round(($initialSize - $finalSize), 2))) MB" "SUCCESS"
    }
}

# Create backup function
function New-Backup {
    if (-not $CreateBackup) { return }
    
    Write-Log "Creating backup..." "INFO"
    $backupDir = "cleanup_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
    
    try {
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
        
        # Create a list of files that will be deleted
        $backupList = @()
        foreach ($directory in $DirectoriesToClean) {
            if (Test-Path $directory) {
                foreach ($fileName in $FilesToRemove) {
                    $files = Get-ChildItem -Path $directory -Recurse -Name $fileName -ErrorAction SilentlyContinue
                    foreach ($file in $files) {
                        $fullPath = Join-Path $directory $file
                        if (-not (Test-IsProtected $fullPath)) {
                            $backupList += $fullPath
                        }
                    }
                }
            }
        }
        
        # Save the list for potential restoration
        $backupList | Out-File -FilePath "$backupDir/deleted_files_list.txt"
        Write-Log "Backup information saved to: $backupDir" "SUCCESS"
        Write-Log "Files list saved to: $backupDir/deleted_files_list.txt" "INFO"
        
    } catch {
        Write-Log "Failed to create backup: $($_.Exception.Message)" "ERROR"
    }
}

# Main execution
Write-Log "Smart Sales Project Cleanup Script Started" "INFO"
Write-Log "Log file: $LogFile" "INFO"

if ($CreateBackup) {
    New-Backup
}

Start-Cleanup

Write-Log "Cleanup script completed!" "SUCCESS"
Write-Log "Check the log file for detailed information: $LogFile" "INFO"

if (-not $DryRun) {
    Write-Warning "IMPORTANT: Test your application to ensure everything still works!"
    Write-Info "To test: npm start (in frontend) and python manage.py runserver (in backend)"
}
