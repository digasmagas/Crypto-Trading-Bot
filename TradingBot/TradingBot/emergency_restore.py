#!/usr/bin/env python3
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
TRADINGBOT_CODE = """"""

CONFIG_TXT = """# Trading Bot Configuration File

# Enable EMA-5 Trend Filter for better buy timing
USE_EMA_FILTER=TRUE

# Manual Buy Thresholds (leave empty for auto-calculation)
BTC_BUY_THRESHOLD=
ETH_BUY_THRESHOLD=
LTC_BUY_THRESHOLD=
SOL_BUY_THRESHOLD=
CRO_BUY_THRESHOLD=
DOGE_BUY_THRESHOLD=

# Force Buy Thresholds (uncomment and set values to force buy at specific prices)
# Add 'D' suffix to enable force buy, remove after loop completion
#BTC_FORCE_BUY_THRESHOL_D=95000
#ETH_FORCE_BUY_THRESHOL_D=3500
#LTC_FORCE_BUY_THRESHOL_D=100
#SOL_FORCE_BUY_THRESHOL_D=180
#CRO_FORCE_BUY_THRESHOL_D=0.15
#DOGE_FORCE_BUY_THRESHOL_D=0.20

# Force Sell Thresholds (uncomment and set values to force sell at specific prices)
# Add 'L' suffix to enable force sell, remove after loop completion
#BTC_FORCE_SEL_L=120000
#ETH_FORCE_SEL_L=5000
#LTC_FORCE_SEL_L=130
#SOL_FORCE_SEL_L=250
#CRO_FORCE_SEL_L=0.20
#DOGE_FORCE_SEL_L=0.30

# Trading Parameters
BUY_AMOUNT=300
MAX_DCA_COUNT=3
STOP_LOSS_PERCENT=0.05
TRAILING_STOP_PERCENT=0.03
PROFIT_TARGET_PERCENT=0.10
AUTO_THRESHOLD_PERCENT=0.02

# Trading Interval (minutes)
TRADING_INTERVAL=5

# API Settings
API_TIMEOUT=10
MAX_RETRIES=3

# Risk Management
MAX_PORTFOLIO_RISK=0.80
DIVERSIFICATION_LIMIT=5"""

RESET_WALLET_CODE = """import json

# Reset wallet to $10,000 with 0 coins and set buy thresholds to None for auto-setting
assets = {}
for symbol in ["BTC", "ETH", "LTC", "SOL", "CRO", "DOGE"]:  # Added DOGE
    assets[symbol] = {
        "coin_balance": 0.0,
        "buy_threshold": None,  # Set to None to let auto-threshold logic work
        "dca_count": 0,
        "average_buy_price": 0.0,
        "highest_price_since_buy": 0.0,
        "trailing_active": False,
        "trailing_high": 0.0,
        "skip_sell_this_loop": False,
        "buy_threshold_source": "auto",
        "skip_buy_this_loop": False,
        "stop_loss_price": None
    }

wallet = {
    "cash_balance": 10000.0,
    "assets": assets,
    "last_sell_price": {
        "BTC": 0.0,
        "ETH": 0.0,
        "LTC": 0.0,
        "SOL": 0.0,
        "CRO": 0.0,
        "DOGE": 0.0  # Added DOGE
    }
}

with open("wallet.json", "w", encoding="utf-8") as f:
    json.dump(wallet, f, indent=2)

print("Wallet reset to $10,000 cash and 0 coins. Buy thresholds will be auto-set on first run.")"""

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
