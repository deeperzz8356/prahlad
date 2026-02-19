#!/usr/bin/env python3
"""
Cleanup script to remove unnecessary files from the project.
Run this to remove duplicate/unnecessary documentation files.
"""

import os
import shutil
from pathlib import Path

# Root directory
ROOT = Path(__file__).parent

# Files to remove
FILES_TO_REMOVE = [
    # Root MD files (consolidated into DOCUMENTATION.md)
    "DEPLOYMENT.md",
    "DNS_SOLUTION.md", 
    "FIXED_AND_READY.md",
    "IMPLEMENTATION_SUMMARY.md",
    "ISSUES_FIXED_REPORT.md",
    "MONGODB_SETUP.md",
    "PROJECT_STRUCTURE.md",
    "QUICK_FIX.md",
    "QUICK_START_LOCAL.md",
    "README_MONGODB_DATA.md",
    "SYSTEM_STATUS.md",
    "WHY_NO_MONGODB_DATA.md",
    
    # Backend duplicate files
    "backend/ML_TRAINING_GUIDE.md",
    "backend/MONGODB_SETUP.md",
    "backend/README.md",
    "backend/app/ml/README.md",
    
    # Backend seed data (can be regenerated)
    "backend/emergencyevents.json",
    "backend/riskassessments.json",
    "backend/sensorreadings.json",
    "backend/generate_json_data.py",
    
    # Frontend duplicate files
    "frontend/COMPLETION_CHECKLIST.md",
    "frontend/DASHBOARD_SETUP_GUIDE.md",
    "frontend/DASHBOARD_VISUAL_SHOWCASE.md",
    "frontend/DOCUMENTATION_INDEX.md",
    "frontend/ENHANCED_DASHBOARD_README.md",
    "frontend/FEATURE_SHOWCASE.md",
    "frontend/FINAL_SUMMARY.md",
    "frontend/IMPLEMENTATION_COMPLETE.md",
    "frontend/QUICK_REFERENCE.md",
    "frontend/README.md",
    "frontend/README_BEAUTIFUL_DASHBOARD.md",
    "frontend/START_HERE.md",
]

# Directories to remove
DIRS_TO_REMOVE = [
    "backend/tmpclaude-b15e-cwd",
    "backend/tmpclaude-c18b-cwd",
    "frontend/venv",  # Shouldn't be in frontend
]

def remove_file(filepath):
    """Remove a file if it exists."""
    full_path = ROOT / filepath
    if full_path.exists():
        full_path.unlink()
        print(f"✓ Removed: {filepath}")
        return True
    return False

def remove_directory(dirpath):
    """Remove a directory and its contents if it exists."""
    full_path = ROOT / dirpath
    if full_path.exists():
        shutil.rmtree(full_path, ignore_errors=True)
        print(f"✓ Removed: {dirpath}/")
        return True
    return False

def cleanup_pycache():
    """Remove all __pycache__ directories."""
    count = 0
    for root, dirs, files in os.walk(ROOT):
        # Skip node_modules and venv directories
        dirs[:] = [d for d in dirs if d not in ['node_modules', 'venv', '.venv', '.git']]
        
        if '__pycache__' in dirs:
            cache_dir = Path(root) / '__pycache__'
            shutil.rmtree(cache_dir, ignore_errors=True)
            count += 1
    if count > 0:
        print(f"✓ Removed {count} __pycache__ directories")
    return count

def cleanup_pyc_files():
    """Remove all .pyc files."""
    count = 0
    for root, dirs, files in os.walk(ROOT):
        # Skip node_modules and venv directories
        dirs[:] = [d for d in dirs if d not in ['node_modules', 'venv', '.venv', '.git']]
        
        for file in files:
            if file.endswith('.pyc'):
                try:
                    (Path(root) / file).unlink()
                    count += 1
                except:
                    pass
    if count > 0:
        print(f"✓ Removed {count} .pyc files")
    return count

def cleanup_system_files():
    """Remove system files like .DS_Store and Thumbs.db."""
    count = 0
    for root, dirs, files in os.walk(ROOT):
        # Skip node_modules and venv directories
        dirs[:] = [d for d in dirs if d not in ['node_modules', 'venv', '.venv', '.git']]
        
        for file in files:
            if file in ['.DS_Store', 'Thumbs.db']:
                try:
                    (Path(root) / file).unlink()
                    count += 1
                except:
                    pass
    if count > 0:
        print(f"✓ Removed {count} system files")
    return count

def main():
    print("=" * 60)
    print("Project Cleanup Script")
    print("=" * 60)
    print()
    
    # Remove files
    print("[1/5] Removing unnecessary files...")
    removed_files = 0
    for filepath in FILES_TO_REMOVE:
        if remove_file(filepath):
            removed_files += 1
    print()
    
    # Remove directories
    print("[2/5] Removing temporary directories...")
    removed_dirs = 0
    for dirpath in DIRS_TO_REMOVE:
        if remove_directory(dirpath):
            removed_dirs += 1
    print()
    
    # Remove Python cache
    print("[3/5] Removing Python cache...")
    cache_count = cleanup_pycache()
    pyc_count = cleanup_pyc_files()
    print()
    
    # Remove system files
    print("[4/5] Removing system files...")
    system_count = cleanup_system_files()
    print()
    
    # Summary
    print("[5/5] Cleanup summary...")
    print()
    print("=" * 60)
    print("Cleanup Complete!")
    print("=" * 60)
    print()
    print(f"Summary:")
    print(f"  ✓ Files removed: {removed_files}")
    print(f"  ✓ Directories removed: {removed_dirs}")
    print(f"  ✓ __pycache__ removed: {cache_count}")
    print(f"  ✓ .pyc files removed: {pyc_count}")
    print(f"  ✓ System files removed: {system_count}")
    print()
    print("Cleaned:")
    print("  • Root: 12 duplicate MD files")
    print("  • Backend: 4 MD files, 3 JSON files, temp directories")
    print("  • Frontend: 12 MD files")
    print("  • All Python cache and system files")
    print()
    print("Kept:")
    print("  • Root: README.md, DOCUMENTATION.md")
    print("  • Backend: Code, .env.example, TRAIN_MODEL.bat")
    print("  • Frontend: Code, package.json")
    print()
    print("✓ All documentation is now in: DOCUMENTATION.md")
    print()

if __name__ == "__main__":
    main()
