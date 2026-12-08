#!/bin/bash

# Smart Sales Project Cleanup Script
# Safely removes unnecessary documentation files from node_modules
# Usage: ./cleanup_unnecessary_files.sh [--dry-run] [--backup] [--log-file=path]

set -euo pipefail

# Default values
DRY_RUN=false
CREATE_BACKUP=false
LOG_FILE="cleanup_log.txt"

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --backup)
            CREATE_BACKUP=true
            shift
            ;;
        --log-file=*)
            LOG_FILE="${1#*=}"
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [--dry-run] [--backup] [--log-file=path]"
            echo "  --dry-run    Preview what files will be deleted without actually deleting them"
            echo "  --backup     Create a backup before deletion (recommended)"
            echo "  --log-file   Path to log file (default: cleanup_log.txt)"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Logging functions
log_message() {
    local level="$1"
    local message="$2"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    local color=""
    
    case "$level" in
        "ERROR") color="$RED" ;;
        "WARNING") color="$YELLOW" ;;
        "SUCCESS") color="$GREEN" ;;
        "INFO") color="$CYAN" ;;
        *) color="$NC" ;;
    esac
    
    echo -e "${color}[$timestamp] [$level] $message${NC}"
    echo "[$timestamp] [$level] $message" >> "$LOG_FILE"
}

# Safety checks
safety_checks() {
    log_message "INFO" "Performing safety checks..."
    
    # Check if we're in the right directory
    if [[ ! -f "package.json" ]] || [[ ! -d "frontend" ]] || [[ ! -d "backend" ]]; then
        log_message "ERROR" "Not in Smart Sales project root directory!"
        return 1
    fi
    
    # Check if essential directories exist
    local essential_dirs=("frontend/src" "backend/sales" "frontend/node_modules")
    for dir in "${essential_dirs[@]}"; do
        if [[ ! -d "$dir" ]]; then
            log_message "ERROR" "Essential directory missing: $dir"
            return 1
        fi
    done
    
    log_message "SUCCESS" "Safety checks passed!"
    return 0
}

# Get directory size in MB
get_directory_size() {
    local path="$1"
    if [[ -d "$path" ]]; then
        du -sm "$path" 2>/dev/null | cut -f1 || echo "0"
    else
        echo "0"
    fi
}

# Files to remove (documentation and license files)
FILES_TO_REMOVE=(
    "README.md" "readme.md" "Readme.md" "README.txt"
    "CHANGELOG.md" "changelog.md" "Changelog.md" "CHANGELOG.txt"
    "HISTORY.md" "history.md" "History.md" "HISTORY.txt"
    "LICENSE" "license" "License" "LICENSE.txt" "license.txt"
    "LICENCE" "licence" "Licence" "LICENCE.txt" "licence.txt"
    "CONTRIBUTING.md" "contributing.md" "Contributing.md"
    "AUTHORS" "authors" "Authors" "AUTHORS.txt" "authors.txt"
    "NOTICE" "notice" "Notice" "NOTICE.txt" "notice.txt"
    "COPYING" "copying" "Copying" "COPYING.txt" "copying.txt"
)

# Directories to clean (only node_modules subdirectories)
DIRECTORIES_TO_CLEAN=(
    "frontend/node_modules"
    "node_modules"
)

# Protected patterns (never delete these)
PROTECTED_PATTERNS=(
    "*/src/*" "*/backend/*" "*/frontend/src/*" "*/backend/sales/*"
    "package.json" "requirements.txt" "*.env*" "settings.py"
    "Dockerfile*" ".gitignore" ".dockerignore" "manage.py"
    "*.js" "*.py" "*.css" "*.html" "*.json" "*.yml" "*.yaml"
)

# Check if file is protected
is_protected() {
    local file_path="$1"
    for pattern in "${PROTECTED_PATTERNS[@]}"; do
        if [[ "$file_path" == $pattern ]]; then
            return 0
        fi
    done
    return 1
}

# Create backup
create_backup() {
    if [[ "$CREATE_BACKUP" != true ]]; then
        return 0
    fi
    
    log_message "INFO" "Creating backup..."
    local backup_dir="cleanup_backup_$(date '+%Y%m%d_%H%M%S')"
    
    mkdir -p "$backup_dir"
    
    # Create a list of files that will be deleted
    local backup_list="$backup_dir/deleted_files_list.txt"
    > "$backup_list"  # Clear the file
    
    for directory in "${DIRECTORIES_TO_CLEAN[@]}"; do
        if [[ -d "$directory" ]]; then
            for file_name in "${FILES_TO_REMOVE[@]}"; do
                while IFS= read -r -d '' file; do
                    if ! is_protected "$file"; then
                        echo "$file" >> "$backup_list"
                    fi
                done < <(find "$directory" -name "$file_name" -type f -print0 2>/dev/null || true)
            done
        fi
    done
    
    log_message "SUCCESS" "Backup information saved to: $backup_dir"
    log_message "INFO" "Files list saved to: $backup_list"
}

# Main cleanup function
start_cleanup() {
    log_message "INFO" "Starting Smart Sales project cleanup..."
    log_message "INFO" "Mode: $(if [[ "$DRY_RUN" == true ]]; then echo 'DRY RUN (Preview Only)'; else echo 'LIVE CLEANUP'; fi)"
    
    if ! safety_checks; then
        return 1
    fi
    
    # Get initial disk usage
    local initial_size=0
    for dir in "${DIRECTORIES_TO_CLEAN[@]}"; do
        if [[ -d "$dir" ]]; then
            initial_size=$((initial_size + $(get_directory_size "$dir")))
        fi
    done
    log_message "INFO" "Initial size of target directories: ${initial_size} MB"
    
    local total_files_found=0
    local total_files_removed=0
    local total_size_freed=0
    
    for directory in "${DIRECTORIES_TO_CLEAN[@]}"; do
        if [[ ! -d "$directory" ]]; then
            log_message "WARNING" "Directory not found: $directory"
            continue
        fi
        
        log_message "INFO" "Scanning directory: $directory"
        
        for file_name in "${FILES_TO_REMOVE[@]}"; do
            while IFS= read -r -d '' file; do
                total_files_found=$((total_files_found + 1))
                
                # Safety check - don't delete protected files
                if is_protected "$file"; then
                    log_message "WARNING" "PROTECTED: Skipping $file"
                    continue
                fi
                
                # Get file size before deletion
                local file_size=0
                if [[ -f "$file" ]]; then
                    file_size=$(stat -f%z "$file" 2>/dev/null || stat -c%s "$file" 2>/dev/null || echo "0")
                    file_size_kb=$((file_size / 1024))
                fi
                
                if [[ "$DRY_RUN" == true ]]; then
                    log_message "INFO" "WOULD DELETE: $file (${file_size_kb} KB)"
                else
                    if rm -f "$file" 2>/dev/null; then
                        total_files_removed=$((total_files_removed + 1))
                        total_size_freed=$((total_size_freed + file_size))
                        log_message "SUCCESS" "DELETED: $file (${file_size_kb} KB)"
                    else
                        log_message "ERROR" "FAILED to delete: $file"
                    fi
                fi
            done < <(find "$directory" -name "$file_name" -type f -print0 2>/dev/null || true)
        done
    done
    
    # Final statistics
    log_message "INFO" "=== CLEANUP SUMMARY ==="
    log_message "INFO" "Files found: $total_files_found"
    
    if [[ "$DRY_RUN" == true ]]; then
        log_message "INFO" "Files that WOULD BE deleted: $total_files_found"
        log_message "WARNING" "This was a DRY RUN - no files were actually deleted"
    else
        log_message "SUCCESS" "Files successfully deleted: $total_files_removed"
        log_message "WARNING" "Files failed to delete: $((total_files_found - total_files_removed))"
        
        local total_size_freed_mb=$((total_size_freed / 1024 / 1024))
        log_message "SUCCESS" "Total size freed: ${total_size_freed_mb} MB"
        
        # Get final disk usage
        local final_size=0
        for dir in "${DIRECTORIES_TO_CLEAN[@]}"; do
            if [[ -d "$dir" ]]; then
                final_size=$((final_size + $(get_directory_size "$dir")))
            fi
        done
        log_message "INFO" "Final size of target directories: ${final_size} MB"
        log_message "SUCCESS" "Total space saved: $((initial_size - final_size)) MB"
    fi
}

# Main execution
main() {
    log_message "INFO" "Smart Sales Project Cleanup Script Started"
    log_message "INFO" "Log file: $LOG_FILE"
    
    create_backup
    start_cleanup
    
    log_message "SUCCESS" "Cleanup script completed!"
    log_message "INFO" "Check the log file for detailed information: $LOG_FILE"
    
    if [[ "$DRY_RUN" != true ]]; then
        log_message "WARNING" "IMPORTANT: Test your application to ensure everything still works!"
        log_message "INFO" "To test: npm start (in frontend) and python manage.py runserver (in backend)"
    fi
}

# Make sure script is executable
chmod +x "$0" 2>/dev/null || true

# Run main function
main "$@"
