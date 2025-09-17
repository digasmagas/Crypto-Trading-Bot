#!/usr/bin/env python3
"""
Complete TradingBot Backup Creator
=================================
Creates a single-file backup containing your entire TradingBot setup.
This is the ultimate fallback - everything embedded in one Python file.
"""

import os
import json
from datetime import datetime

def create_complete_backup():
    """Create a complete self-contained backup."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Read all source files
    files_content = {}
    
    # Read TradingBot.py
    if os.path.exists("TradingBot.py"):
        with open("TradingBot.py", "r", encoding="utf-8") as f:
            files_content["TradingBot.py"] = f.read()
    
    # Read config.txt
    if os.path.exists("config.txt"):
        with open("config.txt", "r", encoding="utf-8") as f:
            files_content["config.txt"] = f.read()
    
    # Read wallet.json
    if os.path.exists("wallet.json"):
        with open("wallet.json", "r", encoding="utf-8") as f:
            files_content["wallet.json"] = f.read()
    
    # Read reset_wallet.py
    if os.path.exists("reset_wallet.py"):
        with open("reset_wallet.py", "r", encoding="utf-8") as f:
            files_content["reset_wallet.py"] = f.read()
    
    # Create complete backup file
    backup_filename = f"TradingBot_Complete_Backup_{timestamp}.py"
    
    backup_content = f'''#!/usr/bin/env python3
"""
COMPLETE TRADINGBOT BACKUP - {timestamp}
========================================
This file contains your entire TradingBot setup.
Run this script to restore everything if needed.

Your TradingBot Features:
- 2071-line advanced trading bot
- 16 cryptocurrency pairs
- RSI crossover strategy
- Dynamic profit targets
- EMA-5 trend filter
- Fee-aware calculations
- Conservative position sizing
- 5th DCA cash protection

Usage: python {backup_filename}
"""

import os
import json

# Embedded file contents
FILES = {json.dumps(files_content, indent=2)}

def restore_tradingbot():
    """Restore the complete TradingBot setup."""
    print("?? Restoring TradingBot from complete backup...")
    print(f"?? Backup created: {timestamp}")
    
    # Create TradingBot directory if needed
    if not os.path.exists("TradingBot"):
        os.makedirs("TradingBot")
        print("?? Created TradingBot directory")
    
    # Restore all files
    for filename, content in FILES.items():
        filepath = os.path.join("TradingBot", filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"? Restored: {{filename}}")
    
    print("? TradingBot restoration completed!")
    print("?? You can now run: python TradingBot/TradingBot.py")
    
    # Display current configuration
    print("\\n?? Your TradingBot Configuration:")
    print("- Trading Pairs: 16 cryptocurrencies")
    print("- Max DCA Buys: 5 per coin")
    print("- Starting Balance: $10,000")
    print("- RSI Peak Threshold: 80")
    print("- Stop Loss: 5%")
    print("- EMA Filter: Check config.txt")

if __name__ == "__main__":
    restore_tradingbot()
'''
    
    with open(backup_filename, "w", encoding="utf-8") as f:
        f.write(backup_content)
    
    print(f"? Complete backup created: {backup_filename}")
    print(f"?? Size: {os.path.getsize(backup_filename):,} bytes")
    print("?? Keep this file safe - it contains your entire setup!")
    return backup_filename

if __name__ == "__main__":
    create_complete_backup()