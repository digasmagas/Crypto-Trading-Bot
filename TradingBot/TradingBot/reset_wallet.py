import json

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

print("Wallet reset to $10,000 cash and 0 coins. Buy thresholds will be auto-set on first run.")