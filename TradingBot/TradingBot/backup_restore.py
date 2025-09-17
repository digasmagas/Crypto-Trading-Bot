#!/usr/bin/env python3
"""
TradingBot Backup & Restore System
==================================

This script creates and restores complete backups of your TradingBot setup.
Run this periodically to save your current state, or use it to restore
if everything gets deleted.

Usage:
  python backup_restore.py backup    # Create a backup
  python backup_restore.py restore   # Restore from backup
  python backup_restore.py list      # List available backups
"""

import os
import json
import shutil
import sys
from datetime import datetime
import zipfile

# Backup configuration
BACKUP_DIR = "TradingBot_Backups"
BACKUP_FILES = [
    "TradingBot.py",
    "config.txt", 
    "wallet.json",
    "reset_wallet.py",
    "price_history.json"
]

def create_backup():
    """Create a complete backup of the TradingBot setup."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"TradingBot_Backup_{timestamp}"
    backup_path = os.path.join(BACKUP_DIR, backup_name)
    
    # Create backup directory
    os.makedirs(backup_path, exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)
    
    print(f"?? Creating backup: {backup_name}")
    
    # Copy all files
    files_backed_up = []
    for filename in BACKUP_FILES:
        if os.path.exists(filename):
            shutil.copy2(filename, backup_path)
            files_backed_up.append(filename)
            print(f"? Backed up: {filename}")
        else:
            print(f"?? File not found: {filename}")
    
    # Create backup info file
    backup_info = {
        "timestamp": timestamp,
        "files": files_backed_up,
        "creation_date": datetime.now().isoformat(),
        "bot_version": "Advanced RSI Crossover v2.0",
        "trading_pairs": 16,
        "features": [
            "RSI Crossover Strategy",
            "Dynamic Profit Targets", 
            "EMA-5 Trend Filter",
            "Fee-Aware Calculations",
            "Conservative Position Sizing",
            "5th DCA Cash Protection"
        ]
    }
    
    with open(os.path.join(backup_path, "backup_info.json"), "w") as f:
        json.dump(backup_info, f, indent=2)
    
    # Create ZIP archive
    zip_path = f"{backup_path}.zip"
    with zipfile.ZipFile(zip_path, 'w') as zipf:
        for root, dirs, files in os.walk(backup_path):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, backup_path)
                zipf.write(file_path, arcname)
    
    print(f"?? Created ZIP archive: {zip_path}")
    print(f"? Backup completed successfully!")
    return backup_path

def list_backups():
    """List all available backups."""
    if not os.path.exists(BACKUP_DIR):
        print("? No backups directory found.")
        return []
    
    backups = []
    for item in os.listdir(BACKUP_DIR):
        item_path = os.path.join(BACKUP_DIR, item)
        if os.path.isdir(item_path) and item.startswith("TradingBot_Backup_"):
            info_file = os.path.join(item_path, "backup_info.json")
            if os.path.exists(info_file):
                try:
                    with open(info_file, "r") as f:
                        info = json.load(f)
                    backups.append((item, info))
                except:
                    backups.append((item, {"creation_date": "Unknown"}))
    
    if not backups:
        print("? No backups found.")
        return []
    
    print("?? Available backups:")
    for i, (name, info) in enumerate(backups, 1):
        date = info.get("creation_date", "Unknown")
        if date != "Unknown":
            try:
                date = datetime.fromisoformat(date).strftime("%Y-%m-%d %H:%M:%S")
            except:
                pass
        print(f"  {i}. {name} (Created: {date})")
    
    return backups

def restore_backup(backup_name=None):
    """Restore from a backup."""
    backups = list_backups()
    if not backups:
        return False
    
    if backup_name is None:
        print("\nSelect a backup to restore:")
        try:
            choice = int(input("Enter backup number: ")) - 1
            if 0 <= choice < len(backups):
                backup_name = backups[choice][0]
            else:
                print("? Invalid selection.")
                return False
        except ValueError:
            print("? Invalid input.")
            return False
    
    backup_path = os.path.join(BACKUP_DIR, backup_name)
    if not os.path.exists(backup_path):
        print(f"? Backup not found: {backup_name}")
        return False
    
    print(f"?? Restoring from backup: {backup_name}")
    
    # Restore files
    restored_files = []
    for filename in BACKUP_FILES:
        backup_file = os.path.join(backup_path, filename)
        if os.path.exists(backup_file):
            shutil.copy2(backup_file, filename)
            restored_files.append(filename)
            print(f"? Restored: {filename}")
        else:
            print(f"?? File not in backup: {filename}")
    
    print(f"? Restoration completed! Restored {len(restored_files)} files.")
    return True

def create_emergency_restore_script():
    """Create a standalone emergency restore script."""
    script_content = '''#!/usr/bin/env python3
"""
EMERGENCY TRADINGBOT RESTORE SCRIPT
===================================
This script contains your complete TradingBot setup embedded within it.
Run this if everything gets deleted and you need to restore from scratch.

Usage: python emergency_restore.py
"""

import os
import json

# Your complete TradingBot.py file is embedded below
TRADINGBOT_CODE = """''' + open("TradingBot.py", "r", encoding="utf-8").read().replace('"""', '\\"""') + '''"""

CONFIG_TXT = """''' + (open("config.txt", "r", encoding="utf-8").read() if os.path.exists("config.txt") else "") + '''"""

RESET_WALLET_CODE = """''' + (open("reset_wallet.py", "r", encoding="utf-8").read().replace('"""', '\\"""') if os.path.exists("reset_wallet.py") else "") + '''"""

def restore_everything():
    """Restore all TradingBot files."""
    print("?? EMERGENCY RESTORE: Restoring TradingBot setup...")
    
    # Create TradingBot directory if it doesn't exist
    if not os.path.exists("TradingBot"):
        os.makedirs("TradingBot")
        print("?? Created TradingBot directory")
    
    # Restore main bot file
    with open("TradingBot/TradingBot.py", "w", encoding="utf-8") as f:
        f.write(TRADINGBOT_CODE)
    print("? Restored TradingBot.py")
    
    # Restore config file
    if CONFIG_TXT.strip():
        with open("TradingBot/config.txt", "w", encoding="utf-8") as f:
            f.write(CONFIG_TXT)
        print("? Restored config.txt")
    
    # Restore reset script
    if RESET_WALLET_CODE.strip():
        with open("TradingBot/reset_wallet.py", "w", encoding="utf-8") as f:
            f.write(RESET_WALLET_CODE)
        print("? Restored reset_wallet.py")
    
    # Create fresh wallet (will be created by bot on first run)
    print("?? Fresh wallet will be created when bot starts")
    
    print("? Emergency restore completed!")
    print("?? All files restored to TradingBot/ directory")
    print("?? You can now run: python TradingBot/TradingBot.py")

if __name__ == "__main__":
    restore_everything()
'''
    
    with open("emergency_restore.py", "w", encoding="utf-8") as f:
        f.write(script_content)
    
    print("?? Created emergency_restore.py - Keep this file safe!")

def main():
    if len(sys.argv) < 2:
        print("Usage: python backup_restore.py [backup|restore|list|emergency]")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "backup":
        create_backup()
        create_emergency_restore_script()
    elif command == "restore":
        restore_backup()
    elif command == "list":
        list_backups()
    elif command == "emergency":
        create_emergency_restore_script()
        print("?? Emergency restore script created!")
    else:
        print("? Unknown command. Use: backup, restore, list, or emergency")

if __name__ == "__main__":
    main()