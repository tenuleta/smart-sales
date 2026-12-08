#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Rollback script for Smart Sales project cleanup
.DESCRIPTION
    This script helps restore the project to its pre-cleanup state by reinstalling dependencies
    or restoring from backup if available.
.PARAMETER RestoreMethod
    Method to use for restoration: 'reinstall' or 'backup'
.PARAMETER BackupDir
    Path to backup directory (if using backup method)
.EXAMPLE
    .\rollback_cleanup.ps1 -RestoreMethod reinstall
    .\rollback_cleanup.ps1 -RestoreMethod backup -BackupDir "cleanup_backup_20241225_143022"
#>

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("reinstall", "backup")]
    [string]$RestoreMethod,
    
    [string]$BackupDir = "",
    [string]$LogFile = "rollback_log.txt"
)

# Color functions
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

# Logging function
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
function Test-ProjectStructure {
    Write-Log "Verifying project structure..." "INFO"
    
    if (-not (Test-Path "package.json") -or -not (Test-Path "frontend") -or -not (Test-Path "backend")) {
        Write-Log "ERROR: Not in Smart Sales project root directory!" "ERROR"
        return $false
    }
    
    Write-Log "Project structure verified!" "SUCCESS"
    return $true
}

# Reinstall method - completely reinstall all dependencies
function Invoke-ReinstallMethod {
    Write-Log "Starting dependency reinstallation..." "INFO"
    
    # Frontend dependencies
    if (Test-Path "frontend/package.json") {
        Write-Log "Reinstalling frontend dependencies..." "INFO"
        
        try {
            # Remove existing node_modules
            if (Test-Path "frontend/node_modules") {
                Write-Log "Removing existing frontend/node_modules..." "INFO"
                Remove-Item -Path "frontend/node_modules" -Recurse -Force
            }
            
            # Reinstall dependencies
            Set-Location "frontend"
            Write-Log "Running npm install..." "INFO"
            $npmResult = & npm install 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Log "Frontend dependencies reinstalled successfully!" "SUCCESS"
            } else {
                Write-Log "Frontend npm install failed: $npmResult" "ERROR"
                return $false
            }
            
            Set-Location ".."
            
        } catch {
            Write-Log "Error during frontend reinstallation: $($_.Exception.Message)" "ERROR"
            Set-Location ".."
            return $false
        }
    }
    
    # Root level dependencies (if any)
    if (Test-Path "package.json") {
        Write-Log "Reinstalling root level dependencies..." "INFO"
        
        try {
            if (Test-Path "node_modules") {
                Write-Log "Removing existing root node_modules..." "INFO"
                Remove-Item -Path "node_modules" -Recurse -Force
            }
            
            Write-Log "Running npm install at root level..." "INFO"
            $npmResult = & npm install 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Log "Root dependencies reinstalled successfully!" "SUCCESS"
            } else {
                Write-Log "Root npm install failed: $npmResult" "ERROR"
                return $false
            }
            
        } catch {
            Write-Log "Error during root reinstallation: $($_.Exception.Message)" "ERROR"
            return $false
        }
    }
    
    # Backend dependencies
    if (Test-Path "backend/requirements.txt") {
        Write-Log "Reinstalling backend dependencies..." "INFO"
        
        try {
            Set-Location "backend"
            
            # Check if virtual environment exists
            if (Test-Path "../.venv/Scripts/Activate.ps1") {
                Write-Log "Activating virtual environment..." "INFO"
                & "../.venv/Scripts/Activate.ps1"
            }
            
            Write-Log "Running pip install..." "INFO"
            $pipResult = & python -m pip install -r requirements.txt 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Log "Backend dependencies reinstalled successfully!" "SUCCESS"
            } else {
                Write-Log "Backend pip install failed: $pipResult" "ERROR"
                Set-Location ".."
                return $false
            }
            
            Set-Location ".."
            
        } catch {
            Write-Log "Error during backend reinstallation: $($_.Exception.Message)" "ERROR"
            Set-Location ".."
            return $false
        }
    }
    
    return $true
}

# Backup method - restore from backup (limited functionality)
function Invoke-BackupMethod {
    if (-not $BackupDir) {
        Write-Log "ERROR: BackupDir parameter required for backup method!" "ERROR"
        return $false
    }
    
    if (-not (Test-Path $BackupDir)) {
        Write-Log "ERROR: Backup directory not found: $BackupDir" "ERROR"
        return $false
    }
    
    Write-Log "Starting restoration from backup: $BackupDir" "INFO"
    
    $backupListFile = Join-Path $BackupDir "deleted_files_list.txt"
    if (-not (Test-Path $backupListFile)) {
        Write-Log "ERROR: Backup file list not found: $backupListFile" "ERROR"
        return $false
    }
    
    Write-Log "WARNING: Backup method has limited functionality." "WARNING"
    Write-Log "The cleanup removed documentation files that cannot be easily restored." "WARNING"
    Write-Log "Recommendation: Use 'reinstall' method instead for complete restoration." "WARNING"
    
    # Show what was deleted
    $deletedFiles = Get-Content $backupListFile
    Write-Log "Files that were deleted ($(($deletedFiles | Measure-Object).Count) total):" "INFO"
    
    $deletedFiles | Select-Object -First 10 | ForEach-Object {
        Write-Log "  $_" "INFO"
    }
    
    if (($deletedFiles | Measure-Object).Count -gt 10) {
        Write-Log "  ... and $(($deletedFiles | Measure-Object).Count - 10) more files" "INFO"
    }
    
    Write-Log "To fully restore, please use: .\rollback_cleanup.ps1 -RestoreMethod reinstall" "WARNING"
    return $false
}

# Test application functionality
function Test-ApplicationFunctionality {
    Write-Log "Testing application functionality..." "INFO"
    
    # Test frontend
    if (Test-Path "frontend/package.json") {
        Write-Log "Testing frontend dependencies..." "INFO"
        
        try {
            Set-Location "frontend"
            $testResult = & npm list --depth=0 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Log "Frontend dependencies check passed!" "SUCCESS"
            } else {
                Write-Log "Frontend dependencies check failed: $testResult" "WARNING"
            }
            
            Set-Location ".."
        } catch {
            Write-Log "Error testing frontend: $($_.Exception.Message)" "ERROR"
            Set-Location ".."
        }
    }
    
    # Test backend
    if (Test-Path "backend/requirements.txt") {
        Write-Log "Testing backend dependencies..." "INFO"
        
        try {
            Set-Location "backend"
            
            if (Test-Path "../.venv/Scripts/Activate.ps1") {
                & "../.venv/Scripts/Activate.ps1"
            }
            
            $testResult = & python -c "import django; print('Django import successful')" 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Log "Backend dependencies check passed!" "SUCCESS"
            } else {
                Write-Log "Backend dependencies check failed: $testResult" "WARNING"
            }
            
            Set-Location ".."
        } catch {
            Write-Log "Error testing backend: $($_.Exception.Message)" "ERROR"
            Set-Location ".."
        }
    }
}

# Main execution
function Start-Rollback {
    Write-Log "Smart Sales Project Rollback Started" "INFO"
    Write-Log "Restore method: $RestoreMethod" "INFO"
    Write-Log "Log file: $LogFile" "INFO"
    
    if (-not (Test-ProjectStructure)) {
        return
    }
    
    $success = $false
    
    switch ($RestoreMethod) {
        "reinstall" {
            $success = Invoke-ReinstallMethod
        }
        "backup" {
            $success = Invoke-BackupMethod
        }
    }
    
    if ($success) {
        Write-Log "Rollback completed successfully!" "SUCCESS"
        Test-ApplicationFunctionality
        
        Write-Log "=== NEXT STEPS ===" "INFO"
        Write-Log "1. Test the frontend: cd frontend && npm start" "INFO"
        Write-Log "2. Test the backend: cd backend && python manage.py runserver" "INFO"
        Write-Log "3. Verify all functionality works as expected" "INFO"
        
    } else {
        Write-Log "Rollback failed or incomplete!" "ERROR"
        Write-Log "Please check the log file for details: $LogFile" "ERROR"
        
        if ($RestoreMethod -eq "backup") {
            Write-Log "Try using reinstall method: .\rollback_cleanup.ps1 -RestoreMethod reinstall" "INFO"
        }
    }
}

# Execute main function
Start-Rollback
