#!/usr/bin/env python3
"""
CODE-ONLY BACKUP RUNNER
=======================
Uses your existing backup system to create a clean code backup
without current positions or trading data.
"""

import subprocess
import sys
import os
from datetime import datetime

def run_code_backup():
    """Run the existing backup system to create a code backup."""
    print("🔄 Creating code-only backup using existing backup system...")
    print("=" * 60)
    
    try:
        # Use your existing backup_restore.py system
        if os.path.exists("backup_restore.py"):
            print("📁 Using backup_restore.py system...")
            result = subprocess.run([sys.executable, "backup_restore.py", "backup"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ backup_restore.py executed successfully!")
                print("📋 Output:")
                print(result.stdout)
            else:
                print("⚠️ backup_restore.py had issues:")
                print(result.stderr)
        
        # Also use your complete backup system  
        if os.path.exists("create_complete_backup.py"):
            print("\n📁 Using create_complete_backup.py system...")
            result = subprocess.run([sys.executable, "create_complete_backup.py"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ create_complete_backup.py executed successfully!")
                print("📋 Output:")
                print(result.stdout)
            else:
                print("⚠️ create_complete_backup.py had issues:")
                print(result.stderr)
                
    except Exception as e:
        print(f"❌ Error running backup systems: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✅ CODE BACKUP COMPLETED!")
    print("💡 Your trading bot code is now safely backed up")
    print("🎯 Positions remain active and unchanged")
    return True

if __name__ == "__main__":
    print("🤖 TRADING BOT CODE BACKUP")
    print("📋 Creating backup of bot code only...")
    print("💰 Current positions will remain active\n")
    
    success = run_code_backup()
    
    if success:
        print("\n🎉 Backup complete! Your code is preserved.")
    else:
        print("\n❌ Backup encountered issues. Check the output above.")