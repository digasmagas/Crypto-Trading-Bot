#!/usr/bin/env python3
"""
SIMPLE CODE BACKUP
==================
Creates a backup of just the trading bot code using your existing systems.
"""

import os
import shutil
from datetime import datetime

def create_code_backup():
    """Create a backup of just the code files."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"TradingBot_Code_Only_{timestamp}"
    
    print(f"🔄 Creating code-only backup: {backup_name}")
    print("=" * 60)
    
    # Create backup directory
    os.makedirs(backup_name, exist_ok=True)
    
    # Code files to backup (no position data)
    code_files = [
        ("TradingBot.py", "Main trading bot (2071+ lines)"),
        ("backup_restore.py", "Backup and restore system"),
        ("create_complete_backup.py", "Complete backup creator"), 
        ("reset_wallet.py", "Wallet reset utility"),
    ]
    
    # Optional files (backup if they exist)
    optional_files = [
        ("config.txt", "Configuration template"),
    ]
    
    backed_up = []
    
    # Backup essential code files
    for filename, description in code_files:
        if os.path.exists(filename):
            shutil.copy2(filename, backup_name)
            backed_up.append((filename, description))
            print(f"✅ {filename} - {description}")
        else:
            print(f"⚠️ {filename} - Not found")
    
    # Backup optional files
    for filename, description in optional_files:
        if os.path.exists(filename):
            shutil.copy2(filename, backup_name)
            backed_up.append((filename, description))
            print(f"💡 {filename} - {description}")
    
    # Create README for the backup
    readme_content = f"""# TradingBot Code Backup
Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Backup Type: Code Only (No Position Data)

## Contents
This backup contains only the trading bot code and utilities.
Current positions and trading data are NOT included.

## Files Backed Up:
"""
    
    for filename, description in backed_up:
        readme_content += f"- {filename}: {description}\n"
    
    readme_content += f"""
## To Restore:
1. Copy these files to your TradingBot directory
2. The bot will create fresh wallet.json on first run
3. Configure config.txt as needed
4. Run: python TradingBot.py

## Features Preserved:
- RSI Crossover Strategy
- Dynamic Profit Targets  
- EMA-5 Trend Filter
- Fee-Aware Calculations
- Conservative Position Sizing
- 5th DCA Cash Protection
- 16 Trading Pairs Support
- All Advanced Features

Your current positions will remain active until you need this backup!
"""
    
    with open(f"{backup_name}/README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    
    print(f"\n📋 Created README.md with backup instructions")
    print("=" * 60)
    print("✅ CODE BACKUP COMPLETED!")
    print(f"📁 Location: {backup_name}/")
    print(f"📊 Files backed up: {len(backed_up)}")
    print("🎯 This backup contains ONLY code - no position data")
    print("💰 Your current trading positions remain active and unchanged")
    
    return backup_name

if __name__ == "__main__":
    print("🤖 TRADING BOT CODE-ONLY BACKUP")
    print("📋 Backing up bot code without position data...")
    print("💡 Your active trades will continue normally\n")
    
    backup_dir = create_code_backup()
    print(f"\n🎉 Success! Your bot code is safely backed up in: {backup_dir}")
    print("🚀 You can continue trading - positions are unchanged")