#!/usr/bin/env python3
# ===========================================================================================
# CRYPTOCURRENCY TRADING BOT - SIMPLIFIED & OPTIMIZED
# ===========================================================================================
# This bot automatically trades multiple cryptocurrency pairs using the Kraken exchange API
# 
# KEY CONCEPTS FOR BEGINNERS:
# - DCA (Dollar Cost Averaging): Buying small amounts over time to reduce risk
# - RSI (Relative Strength Index): Indicator that shows if a coin is oversold (good to buy)
# - Stop-loss: Automatically sells if price drops too much to limit losses
# - Trailing stop: Follows price up and sells if it drops from the highest point
# ===========================================================================================

import requests
import time
from datetime import datetime, date
import json
import os
import numpy as np

# ===========================================================================================
# CONFIGURATION CONSTANTS
# ===========================================================================================

# File names
WALLET_FILE = "wallet.json"
CONFIG_FILE = "config.txt"
PRICE_HISTORY_FILE = "price_history.json"

# Trading pairs configuration
TRADING_PAIRS = {
    "BTC": {"kraken_pair": "XXBTZUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "ETH": {"kraken_pair": "XETHZUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "LTC": {"kraken_pair": "XLTCZUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "SOL": {"kraken_pair": "SOLUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "CRO": {"kraken_pair": "CROUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "DOGE": {"kraken_pair": "XDGUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "XRP": {"kraken_pair": "XXRPZUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "LINK": {"kraken_pair": "LINKUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "ADA": {"kraken_pair": "ADAUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "AVAX": {"kraken_pair": "AVAXUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "DOT": {"kraken_pair": "DOTUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "ATOM": {"kraken_pair": "ATOMUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "ARB": {"kraken_pair": "ARBUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "OP": {"kraken_pair": "OPUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "SUI": {"kraken_pair": "SUIUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
    "TON": {"kraken_pair": "TONUSD", "quote_symbol": "USD", "TRADING_ACTIVE": True},
}

# Trading parameters
MAX_DCA_BUYS = 5
LAUNCH_BALANCE = 10000.0
TRADING_FEE_PCT = 0.0026
FIFTH_DCA_MIN_CASH_RATIO = 0.20
MIN_PROFIT_THRESHOLD = 0.015
RSI_PEAK_THRESHOLD = 80
MIN_BUY_COOLDOWN_SECS = 15 * 60
STOP_LOSS_PCT = 0.05

# Price caching
price_cache = {}
CACHE_DURATION = 10
API_CALL_DELAY = 0.3

# Global variables
recent_prices = {symbol: [] for symbol in TRADING_PAIRS}
last_rsi_values = {symbol: None for symbol in TRADING_PAIRS}

# Initialize log files
open("trade_log.txt", "w", encoding="utf-8").close()
open("dev_log.txt", "w", encoding="utf-8").close()

# ===========================================================================================
# UTILITY FUNCTIONS
# ===========================================================================================

def format_price(price):
    """Format price display based on value."""
    return f"${price:.5f}" if price < 10 else f"${price:.2f}"

def format_percentage(percentage):
    """Format percentage with + or - sign."""
    return f"{percentage:+.2f}%"

def get_timestamp():
    """Get consistent timestamp format."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_portfolio_totals(wallet, live_prices):
    """Returns (total_portfolio_value, total_coin_value)."""
    coin_value = sum(
        wallet["assets"][s]["coin_balance"] * live_prices.get(s, 0.0)
        for s in TRADING_PAIRS
    )
    total = wallet["cash_balance"] + coin_value
    return total, coin_value

def print_in_two_columns(lines, rows=8, col_width=42):
    """Print items in two columns."""
    left = lines[:rows]
    right = lines[rows:rows*2]
    left += [""] * (rows - len(left))
    right += [""] * (rows - len(right))
    for i in range(rows):
        print(f"{left[i]:<{col_width}} | {right[i]}")

# ===========================================================================================
# LOGGING FUNCTIONS
# ===========================================================================================

def log_to_file(message):
    """Write trading events to main log file."""
    try:
        with open("trade_log.txt", "a", encoding="utf-8") as f:
            f.write(f"{message}\n")
    except Exception as log_err:
        print(f"Logging failed: {log_err}")

def dev_log(message):
    """Write technical information to developer log."""
    timestamp = get_timestamp()
    try:
        with open("dev_log.txt", "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {message}\n")
    except Exception as log_err:
        print(f"Dev logging failed: {log_err}")

# ===========================================================================================
# WALLET MANAGEMENT
# ===========================================================================================

def load_wallet():
    """Load wallet data or create new one."""
    if os.path.exists(WALLET_FILE):
        try:
            with open(WALLET_FILE, "r", encoding="utf-8") as f:
                wallet = json.load(f)
            
            # Ensure all required fields exist
            if "assets" not in wallet:
                wallet["assets"] = {}
            
            added = False
            for symbol in TRADING_PAIRS:
                if symbol not in wallet["assets"]:
                    wallet["assets"][symbol] = {
                        "coin_balance": 0.0,
                        "buy_threshold": None,
                        "dca_count": 0,
                        "average_buy_price": 0.0,
                        "highest_price_since_buy": 0.0,
                        "trailing_active": False,
                        "trailing_high": 0.0,
                        "skip_sell_this_loop": False,
                        "buy_threshold_source": "auto",
                        "skip_buy_this_loop": False,
                        "stop_loss_price": None,
                        "last_buy_ts": 0
                    }
                    added = True
                
                # Add missing fields to existing assets
                required_fields = {
                    "trailing_active": False,
                    "trailing_high": 0.0,
                    "skip_sell_this_loop": False,
                    "last_buy_ts": 0,
                    "buy_threshold_source": "auto",
                    "skip_buy_this_loop": False,
                    "stop_loss_price": None
                }
                
                for field, default_value in required_fields.items():
                    if field not in wallet["assets"][symbol]:
                        wallet["assets"][symbol][field] = default_value
                        added = True
            
            if added:
                save_wallet(wallet)
            return wallet
            
        except Exception as e:
            dev_log(f"Failed to load wallet.json: {e}")
    
    # Create new wallet
    assets = {}
    for symbol in TRADING_PAIRS:
        assets[symbol] = {
            "coin_balance": 0.0,
            "buy_threshold": None,
            "dca_count": 0,
            "average_buy_price": 0.0,
            "highest_price_since_buy": 0.0,
            "trailing_active": False,
            "trailing_high": 0.0,
            "skip_sell_this_loop": False,
            "buy_threshold_source": "auto",
            "skip_buy_this_loop": False,
            "stop_loss_price": None,
            "last_buy_ts": 0
        }
    
    wallet = {
        "cash_balance": LAUNCH_BALANCE,
        "assets": assets
    }
    
    save_wallet(wallet)
    print(f"Created new wallet.json with ${LAUNCH_BALANCE} starting balance")
    return wallet

def save_wallet(wallet):
    """Save wallet state to file."""
    try:
        with open(WALLET_FILE, "w", encoding="utf-8") as f:
            json.dump(wallet, f, indent=2)
    except Exception as e:
        dev_log(f"Failed to save wallet.json: {e}")

# ===========================================================================================
# CONFIGURATION READING
# ===========================================================================================

def read_thresholds():
    """Read config file for manual trading commands."""
    force_buy = {}
    force_sell = {}
    config_flags = {"USE_EMA_FILTER": False}
    
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        for line in lines:
            original_line = line.strip()
            line = original_line
            
            if not line or line.startswith("#") or "=" not in line:
                continue
            
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            
            if key == "USE_EMA_FILTER":
                config_flags["USE_EMA_FILTER"] = value.upper() == "TRUE"
                dev_log(f"EMA Filter setting: {config_flags['USE_EMA_FILTER']}")
                continue
            
            for symbol in TRADING_PAIRS:
                force_buy_patterns = [
                    f"{symbol}_FORCE_BUY_THRESHOLD",
                    f"{symbol}_FORCE_BUY_THRESHOL",
                    f"{symbol}_BUY_THRESHOLD",
                    f"{symbol}_BUY_THRESHOL"
                ]
                
                if key in force_buy_patterns:
                    try:
                        force_buy[symbol] = float(value)
                        dev_log(f"Force buy threshold set for {symbol}: {value}")
                    except ValueError:
                        dev_log(f"Invalid force buy value: {original_line}")
                    break
                
                force_sell_patterns = [
                    f"{symbol}_FORCE_SELL",
                    f"{symbol}_FORCE_SEL"
                ]
                
                if key in force_sell_patterns:
                    force_sell[symbol] = value.upper() == "TRUE"
                    dev_log(f"Force sell set for {symbol}: {value.upper() == 'TRUE'}")
                    break
    
    except FileNotFoundError:
        dev_log("Config file not found - using default settings")
    except Exception as e:
        dev_log(f"Error reading config.txt: {e}")
    
    return force_buy, force_sell, config_flags

# ===========================================================================================
# PRICE HISTORY MANAGEMENT
# ===========================================================================================

def save_price_history(recent_prices):
    """Save price history to file."""
    try:
        with open("price_history.json", "w", encoding="utf-8") as f:
            json.dump(recent_prices, f, indent=2)
        dev_log("Price history saved successfully")
    except Exception as e:
        dev_log(f"Failed to save price history: {e}")

def load_price_history():
    """Load price history from file."""
    try:
        if os.path.exists("price_history.json"):
            with open("price_history.json", "r", encoding="utf-8") as f:
                loaded_prices = json.load(f)
            
            missing_symbols = []
            for symbol in TRADING_PAIRS:
                if symbol not in loaded_prices:
                    loaded_prices[symbol] = []
                    missing_symbols.append(symbol)
            
            dev_log(f"Price history loaded successfully")
            for symbol, prices in loaded_prices.items():
                if symbol in TRADING_PAIRS:
                    dev_log(f"  {symbol}: {len(prices)} price points loaded")
            
            if missing_symbols:
                dev_log(f"Missing symbols added to price history: {missing_symbols}")
            
            return loaded_prices
        else:
            dev_log("No price_history.json file found, starting fresh")
            fresh_prices = {symbol: [] for symbol in TRADING_PAIRS}
            dev_log(f"Created fresh price history for {len(TRADING_PAIRS)} symbols")
            return fresh_prices
    except Exception as e:
        dev_log(f"Failed to load price history: {e}")
        fallback_prices = {symbol: [] for symbol in TRADING_PAIRS}
        dev_log(f"Created fallback price history for {len(TRADING_PAIRS)} symbols")
        return fallback_prices

# ===========================================================================================
# PRICE FETCHING
# ===========================================================================================

def fetch_live_price(symbol, pair_info, max_retries=2):
    """Fetch current market price from Kraken with caching and retry logic."""
    current_time = time.time()
    cache_key = symbol
    
    # Check cache first
    if cache_key in price_cache:
        cached_price, cached_time = price_cache[cache_key]
        if current_time - cached_time < CACHE_DURATION and cached_price > 0:
            dev_log(f"Using cached price for {symbol}: {cached_price}")
            return cached_price

    # Fetch fresh price
    for attempt in range(max_retries + 1):
        ticker_key = pair_info.get("kraken_pair")
        url = f"https://api.kraken.com/0/public/Ticker?pair={ticker_key}"
        
        dev_log(f"Fetching fresh price for {symbol} using ticker {ticker_key} (Attempt {attempt + 1})")
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive'
            }
            
            response = requests.get(url, timeout=15, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            if data.get('error') and data['error']:
                dev_log(f"Kraken API error for {symbol}: {data['error']}")
                break

            result = data.get('result', {})
            if not result:
                dev_log(f"No result data for {symbol}")
                break
                
            ticker = result.get(ticker_key)
            
            if not ticker or 'c' not in ticker or not ticker['c']:
                dev_log(f"No ticker or price found for {symbol}")
                break
                
            price = float(ticker['c'][0])
            dev_log(f"Successfully fetched {symbol} price: {price}")
            
            price_cache[cache_key] = (price, time.time())
            return price
            
        except Exception as e:
            dev_log(f"Error fetching price for {symbol}: {e}")

        if attempt < max_retries:
            dev_log(f"Price fetch failed for {symbol}, retrying in 1 second...")
            time.sleep(1)

    # Try stale cache as fallback
    if cache_key in price_cache:
        cached_price, cached_time = price_cache[cache_key]
        if cached_price > 0:
            age = time.time() - cached_time
            dev_log(f"Using stale cached price for {symbol}: ${cached_price} (age: {age:.0f}s)")
            return cached_price
    
    dev_log(f"All attempts failed for {symbol}, returning 0.0")
    return 0.0

# ===========================================================================================
# TECHNICAL ANALYSIS
# ===========================================================================================

def calculate_rsi(prices, period=14):
    """Calculate RSI (Relative Strength Index)."""
    if len(prices) < period + 1:
        return None

    deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    gains = [d for d in deltas if d > 0]
    losses = [-d for d in deltas if d < 0]
    
    avg_gain = sum(gains[-period:]) / period if gains else 0.00001
    avg_loss = sum(losses[-period:]) / period if losses else 0.00001

    try:
        rs = avg_gain / avg_loss
    except ZeroDivisionError:
        rs = 100
    
    rsi = 100 - (100 / (1 + rs))
    return round(rsi, 2)

def get_market_sentiment():
    """Analyze market sentiment by counting oversold coins."""
    oversold_count = 0
    
    for symbol in TRADING_PAIRS:
        prices = recent_prices.get(symbol)
        if not prices:
            continue
        
        rsi = calculate_rsi(prices)
        if rsi is not None and rsi < 30:
            oversold_count += 1
            
    if oversold_count >= 4:
        return "PANIC_BUY"
    elif oversold_count >= 2:
        return "BEARISH"
    else:
        return "NEUTRAL"

def get_rsi_threshold(symbol):
    """Calculate adaptive RSI threshold based on volatility."""
    prices = recent_prices[symbol]
    if len(prices) < 10:
        return 30
    
    recent_prices_subset = prices[-10:]
    volatility = np.std(recent_prices_subset) / np.mean(recent_prices_subset)
    
    if volatility > 0.1:
        return 35
    elif volatility > 0.05:
        return 30
    else:
        return 25

def calculate_smart_reentry_threshold(price, rsi):
    """Calculate intelligent re-entry price after selling."""
    if rsi is not None:
        if rsi > 70:
            return price * 0.99
        elif rsi < 40:
            return price * 0.97
    return price * 0.98

def calculate_current_volatility(symbol):
    """Calculate current volatility for dynamic profit targeting."""
    prices = recent_prices.get(symbol, [])
    if len(prices) < 10:
        return 0.05
    
    recent_subset = prices[-10:]
    return np.std(recent_subset) / np.mean(recent_subset)

def calculate_ema(prices, period=5):
    """Calculate Exponential Moving Average."""
    if len(prices) < period:
        return None
    
    ema = sum(prices[-period:]) / period
    multiplier = 2 / (period + 1)
    
    for price in prices[-period+1:]:
        ema = (price - ema) * multiplier + ema
    
    return round(ema, 6)

# ===========================================================================================
# STOP-LOSS AND TRAILING STOP MANAGEMENT
# ===========================================================================================

def update_highest_price_since_buy(asset, price, symbol, wallet):
    """Track highest price since buying."""
    old_high = asset.get("highest_price_since_buy", 0.0)
    if price > old_high:
        asset["highest_price_since_buy"] = price
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dev_log(f"{symbol} highest_price_since_buy updated at {ts}: {old_high:.2f} -> {price:.2f}")
        save_wallet(wallet)

def update_trailing_high(asset, price, symbol, wallet):
    """Update trailing high price if current price is higher."""
    old_trail = asset["trailing_high"]
    if price > old_trail:
        asset["trailing_high"] = price
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dev_log(f"{symbol} trailing_high updated at {ts}: {old_trail:.2f} -> {price:.2f}")
        save_wallet(wallet)

def activate_trailing_stop(asset, price, avg_buy_price, symbol, wallet):
    """Activate trailing stop-loss when profitable."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    dev_log(f"{symbol} Trailing stop-loss ACTIVATED at {ts}: trailing_high set to {price:.2f}")
    
    asset["trailing_active"] = True
    asset["trailing_high"] = price
    
    log_to_file(f"[{ts}] ?? {symbol} Trailing stop-loss ACTIVATED at ${price:.2f} (avg buy: ${avg_buy_price:.2f})")
    save_wallet(wallet)

def update_stop_loss_price(asset, wallet):
    """Update stop-loss price based on average buy price."""
    if asset["average_buy_price"] > 0:
        new_stop = round(asset["average_buy_price"] * (1 - STOP_LOSS_PCT), 2)
        if asset.get("stop_loss_price") != new_stop:
            asset["stop_loss_price"] = new_stop
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            dev_log(f"Stop-loss updated at {ts}: {asset['stop_loss_price']}")
            save_wallet(wallet)
    else:
        if asset.get("stop_loss_price") is not None:
            asset["stop_loss_price"] = None
            save_wallet(wallet)

# ===========================================================================================
# TRADE EXECUTION
# ===========================================================================================

def perform_buy(symbol, asset, price, wallet, live_prices, rsi):
    """Execute a buy order using DCA strategy."""
    coin_balance = asset["coin_balance"]
    avg_buy_price = asset["average_buy_price"]
    dca_count = asset["dca_count"]
    cash_balance = wallet["cash_balance"]
    
    total_wallet_value = cash_balance + sum(
        wallet["assets"][s]["coin_balance"] * live_prices.get(s, 0)
        for s in TRADING_PAIRS
    )
    
    # Conservative buy sizing
    market_sentiment = get_market_sentiment()
    
    if rsi is not None:
        if rsi < 20:
            buy_pct = 0.08
        elif rsi < 25:
            buy_pct = 0.06
        elif rsi < 30:
            buy_pct = 0.04
        else:
            buy_pct = 0.02
    else:
        buy_pct = 0.03

    if market_sentiment == "PANIC_BUY":
        buy_pct *= 1.25
        dev_log(f"Market sentiment is PANIC_BUY, increasing buy percentage to {buy_pct:.2%}")
    
    buy_amount_usd = min(total_wallet_value * buy_pct, cash_balance)
    
    # Safety cap at 12% of portfolio
    max_single_trade = total_wallet_value * 0.12
    if buy_amount_usd > max_single_trade:
        buy_amount_usd = max_single_trade
        buy_pct = max_single_trade / total_wallet_value
        dev_log(f"{symbol} BUY capped at 12% of portfolio for safety: ${buy_amount_usd:.2f}")
    
    if buy_amount_usd <= 0:
        dev_log(f"{symbol} BUY aborted: insufficient funds (${buy_amount_usd:.2f})")
        return False
    
    # Execute purchase
    coin_bought = (buy_amount_usd / price) * (1 - TRADING_FEE_PCT)
    asset["coin_balance"] += coin_bought
    wallet["cash_balance"] -= buy_amount_usd
    
    # Update average buy price
    if avg_buy_price == 0.0 or coin_balance == 0.0:
        asset["average_buy_price"] = price
    else:
        total_coins = coin_balance + coin_bought
        asset["average_buy_price"] = ((avg_buy_price * coin_balance) + (price * coin_bought)) / total_coins
    
    asset["dca_count"] += 1
    update_stop_loss_price(asset, wallet)
    asset["last_buy_ts"] = int(time.time())
    
    # Logging
    price_display = format_price(price)
    buy_amount_display = f"${buy_amount_usd:.2f}"
    
    msg = f"[{get_timestamp()}] ?? {symbol} BUY: Bought {coin_bought:.6f} {symbol} at {price_display} using {buy_amount_display} ({buy_pct*100:.1f}% of wallet) [DCA {asset['dca_count']}/{MAX_DCA_BUYS}]"
    print(msg)
    log_to_file(msg)
    
    # Set new buy threshold
    asset["buy_threshold"] = round(price * 0.99, 5 if price < 10 else 2)
    asset["buy_threshold_source"] = "auto"
    
    # Prevent immediate trading
    asset["skip_sell_this_loop"] = True
    asset["skip_buy_this_loop"] = True
    
    save_wallet(wallet)
    
    threshold_display = format_price(asset['buy_threshold'])
    avg_buy_display = format_price(asset['average_buy_price'])
    
    dev_log(f"{symbol} BUY executed: DCA_COUNT={asset['dca_count']}, new_threshold={threshold_display}, avg_buy={avg_buy_display}, stop_loss=${asset.get('stop_loss_price', 'None')}")

    return True

def perform_sell(symbol, asset, price, wallet, sell_type, live_prices, rsi):
    """Execute a sell order with fee-aware profit calculations."""
    coin_balance = asset["coin_balance"]
    
    if coin_balance <= 0 or price <= 0:
        dev_log(f"{symbol} SELL aborted: coin_balance={coin_balance}, price={price}")
        return False
    
    usd_earned = coin_balance * price * (1 - TRADING_FEE_PCT)
    
    # Calculate real profit after fees
    avg_buy_price = asset["average_buy_price"]
    total_cost_basis = coin_balance * avg_buy_price
    net_profit = usd_earned - total_cost_basis
    real_profit_after_fees = net_profit - (total_cost_basis * TRADING_FEE_PCT)
    profit_percentage = (real_profit_after_fees / total_cost_basis) * 100 if total_cost_basis > 0 else 0
    
    # Determine sell type
    sell_types = {
        "force": ("??", "Force Sell"),
        "trailing": ("??", "Trailing Stop-Loss"),
        "stop_loss": ("??", "Stop-Loss"),
        "rsi_peak": ("??", "RSI Peak Sell"),
        "dca_exit": ("??", "DCA Exit")
    }
    emoji, reason = sell_types.get(sell_type, ("??", "Sell"))
    
    price_display = format_price(price)
    profit_display = f"(+{profit_percentage:.2f}% after fees)" if real_profit_after_fees >= 0 else f"({profit_percentage:.2f}% after fees)"
    
    msg = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {emoji} {symbol} {reason}: Sold {coin_balance:.6f} {symbol} at {price_display}, received ${usd_earned:.2f} {profit_display} [{reason}]"
    
    # Execute sale
    wallet["cash_balance"] += usd_earned
    
    # Reset tracking data
    asset["coin_balance"] = 0.0
    asset["average_buy_price"] = 0.0
    asset["dca_count"] = 0
    asset["highest_price_since_buy"] = 0.0
    asset["trailing_active"] = False
    asset["trailing_high"] = 0.0
    asset["stop_loss_price"] = None
    
    # Set smart re-entry threshold
    smart_threshold = calculate_smart_reentry_threshold(price, rsi)
    asset["buy_threshold"] = round(smart_threshold, 5 if price < 10 else 2)
    asset["buy_threshold_source"] = "auto"
    
    wallet.setdefault("last_sell_price", {})[symbol] = price
    
    threshold_display = format_price(asset['buy_threshold'])
    dev_log(f"{symbol} {reason} executed at {price_display}, REAL profit after fees: {profit_percentage:.2f}%, BUY_THRESHOLD set to {threshold_display}")
    print(msg)
    log_to_file(msg)
    
    save_wallet(wallet)
    return True

# ===========================================================================================
# TRADING DECISION LOGIC
# ===========================================================================================

class TradingDecision:
    """Encapsulates trading decision logic."""
    
    def __init__(self, symbol, asset, price, rsi, cash_balance, wallet, live_prices):
        self.symbol = symbol
        self.asset = asset
        self.price = price
        self.rsi = rsi
        self.cash_balance = cash_balance
        self.wallet = wallet
        self.live_prices = live_prices
        
    def should_force_sell(self, force_sell):
        """Check if force sell command is active."""
        return (force_sell.get(self.symbol, False) and 
                self.asset["coin_balance"] > 0)
    
    def should_force_buy(self, force_buy):
        """Check if force buy command should trigger."""
        return (force_buy.get(self.symbol, None) is not None and
                self.price <= force_buy[self.symbol] and
                self.cash_balance > 0 and
                not self.asset.get("skip_buy_this_loop", False))
    
    def rsi_crossed_up(self, prev_rsi, current_rsi, threshold):
        """Check if RSI crossed up through threshold."""
        if prev_rsi is None or current_rsi is None:
            return False
        return prev_rsi < threshold and current_rsi >= threshold
    
    def should_dca_buy(self, config_flags=None):
        """Determine if DCA buy should be executed using RSI crossover strategy."""
        dca_count = self.asset["dca_count"]
        config_flags = config_flags or {}
        
        # RSI crossover check
        if self.rsi is None:
            return False
        
        adaptive_threshold = get_rsi_threshold(self.symbol)
        prev_rsi = last_rsi_values.get(self.symbol)
        
        if not self.rsi_crossed_up(prev_rsi, self.rsi, adaptive_threshold):
            return False
        
        dev_log(f"{self.symbol} RSI CROSSOVER detected: {prev_rsi} -> {self.rsi} (threshold: {adaptive_threshold})")
        
        # Buy cooldown check
        current_time = int(time.time())
        last_buy_time = self.asset.get("last_buy_ts", 0)
        time_since_last_buy = current_time - last_buy_time
        
        if time_since_last_buy < MIN_BUY_COOLDOWN_SECS:
            cooldown_remaining = MIN_BUY_COOLDOWN_SECS - time_since_last_buy
            dev_log(f"{self.symbol} BUY BLOCKED: Cooldown active, {cooldown_remaining}s remaining")
            return False
        
        # Price threshold check
        if self.asset["buy_threshold"] is None or self.price >= self.asset["buy_threshold"]:
            return False
        
        # 5th DCA cash guard
        if self.asset["dca_count"] + 1 == MAX_DCA_BUYS:
            total, _ = get_portfolio_totals(self.wallet, self.live_prices)
            cash_ratio = (self.wallet["cash_balance"] / total) if total > 0 else 0.0
            if cash_ratio < FIFTH_DCA_MIN_CASH_RATIO:
                dev_log(f"{self.symbol} 5th DCA BLOCKED: cash ratio {cash_ratio:.1%} < required {FIFTH_DCA_MIN_CASH_RATIO:.0%}")
                return False
        
        return (self.cash_balance > 0 and
                dca_count < MAX_DCA_BUYS and
                not self.asset.get("skip_buy_this_loop", False))

def check_sell_conditions(symbol, asset, price, wallet, live_prices, rsi):
    """Check and execute sell conditions with dynamic profit targets."""
    coin_balance = asset["coin_balance"]
    avg_buy_price = asset["average_buy_price"]
    
    if coin_balance <= 0 or avg_buy_price <= 0:
        return False
    
    # Calculate profit after fees
    total_fee_impact = TRADING_FEE_PCT * 2
    breakeven_price = avg_buy_price * (1 + total_fee_impact)
    
    if price > breakeven_price:
        profit_after_fees = ((price - breakeven_price) / avg_buy_price) * 100
    else:
        profit_after_fees = ((price - avg_buy_price) / avg_buy_price) * 100
    
    # Dynamic profit targets
    market_sentiment = get_market_sentiment()
    volatility = calculate_current_volatility(symbol)
    
    if volatility > 0.08:
        min_rsi_profit = 1.0
        min_dca_profit = 2.0
    elif market_sentiment == "PANIC_BUY":
        min_rsi_profit = 1.2
        min_dca_profit = 2.2
    else:
        min_rsi_profit = MIN_PROFIT_THRESHOLD * 100
        min_dca_profit = 2.8
    
    # RSI peak sell
    if (rsi is not None and rsi > RSI_PEAK_THRESHOLD and 
        profit_after_fees >= min_rsi_profit and 
        coin_balance > 0):
        
        ts = get_timestamp()
        dev_log(f"{symbol} RSI PEAK SELL triggered at {ts}: RSI={rsi}, profit_after_fees={profit_after_fees:.2f}%, target={min_rsi_profit:.1f}%")
        log_to_file(f"[{ts}] ?? {symbol} RSI PEAK SELL: RSI={rsi} at {format_price(price)} (+{profit_after_fees:.2f}% after fees)")
        return perform_sell(symbol, asset, price, wallet, "rsi_peak", live_prices, rsi)

    # Max DCA profit exit
    if (asset["dca_count"] == MAX_DCA_BUYS and 
        profit_after_fees >= min_dca_profit):
        
        ts = get_timestamp()
        dev_log(f"{symbol} DCA MAX SELL triggered at {ts}: price={format_price(price)}, profit_after_fees={profit_after_fees:.2f}%, target={min_dca_profit:.1f}%")
        log_to_file(f"[{ts}] ?? {symbol} DCA MAX SELL: Sold after 5 DCA buys at {format_price(price)} (+{profit_after_fees:.2f}% after fees)")
        return perform_sell(symbol, asset, price, wallet, "dca_exit", live_prices, rsi)

    # Stop-loss condition
    stop_loss_triggered = (asset.get("stop_loss_price") is not None and
                          price <= asset["stop_loss_price"] and
                          not asset["trailing_active"])
    
    if stop_loss_triggered:
        ts = get_timestamp()
        dev_log(f"{symbol} STOP-LOSS TRIGGERED at {ts}: price {format_price(price)} <= stop_loss_price {format_price(asset['stop_loss_price'])}")
        return perform_sell(symbol, asset, price, wallet, "stop_loss", live_prices, rsi)
    
    # Update tracking data
    update_highest_price_since_buy(asset, price, symbol, wallet)
    
    # Trailing stop activation
    min_trailing_activation = 3.0 if volatility > 0.08 else 4.0
    if (not asset["trailing_active"] and 
        profit_after_fees >= min_trailing_activation):
        activate_trailing_stop(asset, price, avg_buy_price, symbol, wallet)
    
    # Trailing stop sell
    if asset["trailing_active"]:
        update_trailing_high(asset, price, symbol, wallet)
        
        trailing_sell_trigger = price <= asset["trailing_high"] * 0.99
        still_profitable = profit_after_fees >= MIN_PROFIT_THRESHOLD * 100
        
        if trailing_sell_trigger and still_profitable:
            dev_log(f"{symbol} TRAILING STOP: Selling with {profit_after_fees:.2f}% profit after fees")
            return perform_sell(symbol, asset, price, wallet, "trailing", live_prices, rsi)
        elif trailing_sell_trigger and not still_profitable:
            dev_log(f"{symbol} TRAILING STOP: Would trigger but profit after fees only {profit_after_fees:.2f}% - holding")
    
    return False

# ===========================================================================================
# PORTFOLIO DISPLAY
# ===========================================================================================

def print_portfolio_status(wallet, live_prices, price_lines):
    """Display comprehensive portfolio overview."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] === Portfolio Status ===")
    
    print_in_two_columns(price_lines, rows=8, col_width=42)
    print("-" * 85)
    
    cash = wallet["cash_balance"]
    total_coin_value = 0
    
    coin_value_parts = []
    symbols_list = list(TRADING_PAIRS.keys())
    
    for symbol in symbols_list:
        coin_balance = wallet["assets"][symbol]["coin_balance"]
        price = live_prices.get(symbol, 0.0)
        value = coin_balance * price
        total_coin_value += value
        
        value_str = f"${value:.2f}"
        symbol_colon = f"{symbol}: "
        remaining_space = 15 - len(symbol_colon) - 1
        
        formatted_entry = f"{symbol_colon}{value_str:>{remaining_space}} "
        coin_value_parts.append(formatted_entry)

    coins_per_line = 8
    top_line_coins = coin_value_parts[:coins_per_line]
    bottom_line_coins = coin_value_parts[coins_per_line:coins_per_line*2]
    
    while len(top_line_coins) < coins_per_line:
        top_line_coins.append(" " * 15)
    while len(bottom_line_coins) < coins_per_line:
        bottom_line_coins.append(" " * 15)
    
    top_line = "|".join(top_line_coins)
    bottom_line = "|".join(bottom_line_coins)
    
    print(top_line)
    print(bottom_line)

    total = cash + total_coin_value
    print(f"Cash:${cash:.2f} |Coins:${total_coin_value:.2f} |Total:${total:.2f}")
    
    net_change = total - LAUNCH_BALANCE
    net_pct = (net_change / LAUNCH_BALANCE * 100) if LAUNCH_BALANCE > 0 else 0.0
    print(f"?? Net P/L since launch: ${net_change:.2f} ({net_pct:+.2f}%)")
    print("-" * 60 + "\n")

# ===========================================================================================
# MAIN TRADING FUNCTIONS
# ===========================================================================================

def process_asset_trading(symbol, pair_info, wallet, live_prices, force_buy, force_sell, config_flags=None):
    """Process trading logic for a single cryptocurrency."""
    global last_rsi_values
    asset = wallet["assets"][symbol]
    config_flags = config_flags or {}
    
    # Get current price
    price = fetch_live_price(symbol, pair_info)
    live_prices[symbol] = price
    time.sleep(API_CALL_DELAY)
    
    if price <= 0:
        dev_log(f"Skipping {symbol} - invalid price: {price}")
        return False, None

    # Update price history and calculate RSI
    recent_prices[symbol].append(price)
    
    if len(recent_prices[symbol]) > 50:
        recent_prices[symbol] = recent_prices[symbol][-50:]
    
    rsi = None
    if len(recent_prices[symbol]) >= 15:
        rsi = calculate_rsi(recent_prices[symbol])
        if rsi is not None:
            last_rsi_values[symbol] = rsi
            dev_log(f"{symbol} RSI calculated: {rsi}")
        else:
            dev_log(f"{symbol} RSI calculation failed despite sufficient data")
    else:
        dev_log(f"{symbol} RSI calculation skipped: only {len(recent_prices[symbol])} prices (need 15)")
    
    # Initialize asset state
    initialize_asset_state(asset, price, wallet, symbol)
    
    # Create trading decision helper
    cash_balance = wallet["cash_balance"]
    decision = TradingDecision(symbol, asset, price, rsi, cash_balance, wallet, live_prices)
    
    # Check trading conditions
    if decision.should_force_sell(force_sell):
        return handle_force_sell(symbol, asset, price, wallet, live_prices, rsi)
    
    if decision.should_force_buy(force_buy):
        return handle_force_buy(symbol, asset, price, wallet, live_prices, rsi, force_buy)
    
    if decision.should_dca_buy(config_flags):
        return handle_dca_buy(symbol, asset, price, wallet, live_prices, rsi, decision)
    
    if check_sell_conditions(symbol, asset, price, wallet, live_prices, rsi):
        return True, rsi
    
    return False, rsi

def handle_force_sell(symbol, asset, price, wallet, live_prices, rsi):
    """Handle force sell commands."""
    dev_log(f"{symbol} FORCE SELL triggered at price {format_price(price)}")
    
    if perform_sell(symbol, asset, price, wallet, "force", live_prices, rsi):
        asset["buy_threshold"] = price
        asset["buy_threshold_source"] = "force"
        save_wallet(wallet)
        return True, rsi
    
    return False, rsi

def handle_force_buy(symbol, asset, price, wallet, live_prices, rsi, force_buy):
    """Handle force buy commands."""
    dev_log(f"{symbol} FORCE BUY triggered at price {format_price(price)} (threshold: {format_price(force_buy[symbol])})")
    asset["skip_buy_this_loop"] = True
    
    if perform_buy(symbol, asset, price, wallet, live_prices, rsi):
        asset["buy_threshold"] = force_buy[symbol]
        asset["buy_threshold_source"] = "force"
        save_wallet(wallet)
        return True, rsi
    
    return False, rsi

def handle_dca_buy(symbol, asset, price, wallet, live_prices, rsi, decision):
    """Handle DCA buy orders using RSI crossover strategy."""
    prev_rsi = last_rsi_values.get(symbol)
    adaptive_threshold = get_rsi_threshold(symbol)
    
    dev_log(f"{symbol} RSI CROSSOVER BUY triggered: RSI {prev_rsi} -> {rsi} (threshold: {adaptive_threshold}), price={format_price(price)}, threshold={format_price(asset['buy_threshold']) if asset['buy_threshold'] else 'None'}")
    asset["skip_buy_this_loop"] = True
    
    if perform_buy(symbol, asset, price, wallet, live_prices, rsi):
        asset["buy_threshold"] = adaptive_threshold
        asset["buy_threshold_source"] = "auto"
        update_stop_loss_price(asset, wallet)
        save_wallet(wallet)
        return True, rsi
    
    return False, rsi

def initialize_asset_state(asset, price, wallet, symbol):
    """Initialize and update asset tracking state."""
    if "stop_loss_price" not in asset:
        asset["stop_loss_price"] = None
    
    update_stop_loss_price(asset, wallet)
    
    if asset.get("skip_sell_this_loop"):
        asset["skip_sell_this_loop"] = False
    if asset.get("skip_buy_this_loop"):
        asset["skip_buy_this_loop"] = False
        save_wallet(wallet)
    
    # Smart buy threshold auto-set
    if asset["buy_threshold"] is None and price > 0:
        smart_threshold_pct = calculate_smart_threshold_percentage(symbol, price)
        threshold = round(price * (1 - smart_threshold_pct), 5 if price < 10 else 2)
        asset["buy_threshold"] = threshold
        asset["buy_threshold_source"] = "auto"
        save_wallet(wallet)
        
        threshold_display = format_price(threshold)
        price_display = format_price(price)
        dev_log(f"{symbol} auto-set SMART buy_threshold to {threshold_display} ({smart_threshold_pct*100:.1f}% below current price {price_display})")

def calculate_smart_threshold_percentage(symbol, current_price):
    """Calculate intelligent buy threshold percentage based on market conditions."""
    prices = recent_prices.get(symbol, [])
    
    if len(prices) < 10:
        return 0.01
    
    recent_subset = prices[-10:]
    volatility = np.std(recent_subset) / np.mean(recent_subset)
    
    if volatility > 0.08:
        base_threshold = 0.025
    elif volatility > 0.04:
        base_threshold = 0.015
    else:
        base_threshold = 0.008
    
    if len(prices) >= 5:
        recent_trend = (prices[-1] - prices[-5]) / prices[-5]
        if recent_trend < -0.02:
            base_threshold = min(base_threshold * 1.3, 0.035)
    
    return max(0.005, min(0.035, base_threshold))

# ===========================================================================================
# MAIN TRADING LOOP
# ===========================================================================================

def main():
    """Main trading loop."""
    print("?? Trading bot started. Press Ctrl+C to stop.")
    print("?? The bot will now monitor prices and execute trades automatically.")
    print("?? Check trade_log.txt for trading activity and dev_log.txt for technical details.")
    print("-" * 80)
    
    live_prices = {symbol: 0.0 for symbol in TRADING_PAIRS}
    last_rsi_values_display = {symbol: None for symbol in TRADING_PAIRS}
    loop_count = 0
    
    while True:
        try:
            loop_count += 1
            
            force_buy, force_sell, config_flags = read_thresholds()
            price_lines = []
            trades_made_this_loop = False
            
            for symbol, pair_info in TRADING_PAIRS.items():
                if not pair_info.get("TRADING_ACTIVE", True):
                    dev_log(f"Skipping {symbol} as it is marked inactive.")
                    continue
                
                trade_occurred, rsi = process_asset_trading(
                    symbol, pair_info, wallet, live_prices, force_buy, force_sell, config_flags
                )
                
                if rsi is not None:
                    last_rsi_values_display[symbol] = rsi
                
                if trade_occurred:
                    trades_made_this_loop = True
                
                # Build status line
                asset = wallet["assets"][symbol]
                price = live_prices.get(symbol, 0.0)
                price_display = format_price(price)
                
                avg_buy_price = asset.get('average_buy_price', 0.0)
                if avg_buy_price > 0 and asset['coin_balance'] > 0:
                    pl_pct = ((price - avg_buy_price) / avg_buy_price * 100)
                    pl_display = f"({format_percentage(pl_pct)})"
                else:
                    pl_display = ""
                
                trailing_status = " T" if asset.get('trailing_active', False) else "  "
                display_rsi = rsi if rsi is not None else last_rsi_values_display[symbol]
                rsi_display = f"RSI:{display_rsi:.1f}" if display_rsi is not None else "RSI:N/A"
                ema_status = " E" if config_flags.get("USE_EMA_FILTER", False) else ""
                
                status_line = (
                    f"{symbol:<5} {price_display:<10} {pl_display:<9} "
                    f"DCA:{asset['dca_count']}/{MAX_DCA_BUYS}{trailing_status}{ema_status} "
                    f"{rsi_display}"
                )
                price_lines.append(status_line)
            
            print_portfolio_status(wallet, live_prices, price_lines)
            
            # Periodic maintenance
            if loop_count % 5 == 0:
                save_price_history(recent_prices)
                cleanup_price_cache()
            
            time.sleep(60)
            
        except KeyboardInterrupt:
            print("\n?? Trading bot stopped by user.")
            print("?? Saving final wallet state and price history...")
            save_wallet(wallet)
            save_price_history(recent_prices)
            print("? All data saved. Bot stopped safely.")
            break
            
        except Exception as e:
            dev_log(f"FATAL ERROR in main loop: {e}")
            print(f"? An unexpected error occurred: {e}")
            print("?? Bot will retry in 30 seconds...")
            time.sleep(30)

def cleanup_price_cache():
    """Remove old entries from price cache."""
    current_time = time.time()
    expired_keys = []
    
    for symbol, (price, cached_time) in price_cache.items():
        if current_time - cached_time > CACHE_DURATION * 3:
            expired_keys.append(symbol)
    
    for key in expired_keys:
        del price_cache[key]
        dev_log(f"Removed expired cache entry for {key}")
    
    if expired_keys:
        dev_log(f"Cache cleanup: removed {len(expired_keys)} expired entries")

# ===========================================================================================
# STARTUP AND INITIALIZATION
# ===========================================================================================

# Load wallet and price history
wallet = load_wallet()
recent_prices = load_price_history()

# Ensure all symbols are tracked
for symbol in TRADING_PAIRS:
    if symbol not in recent_prices:
        recent_prices[symbol] = []
        dev_log(f"Added missing price history for {symbol}")

for symbol in TRADING_PAIRS:
    if symbol not in last_rsi_values:
        last_rsi_values[symbol] = None
        dev_log(f"Added missing RSI tracking for {symbol}")

save_price_history(recent_prices)

if not os.path.exists(WALLET_FILE):
    save_wallet(wallet)
    print(f"Created new wallet.json with ${LAUNCH_BALANCE} starting balance")

force_buy, force_sell, config_flags = read_thresholds()

# ===========================================================================================
# PROGRAM ENTRY POINT
# ===========================================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("?? CRYPTOCURRENCY TRADING BOT STARTING UP")
    print("=" * 80)
    print(f"?? Starting balance: ${LAUNCH_BALANCE:,.2f}")
    print(f"?? Trading pairs: {', '.join(TRADING_PAIRS.keys())}")
    print(f"?? Max DCA buys per coin: {MAX_DCA_BUYS}")
    print(f"??? Stop-loss percentage: {STOP_LOSS_PCT*100:.1f}%")
    
    force_buy, force_sell, config_flags = read_thresholds()
    ema_status = "ENABLED" if config_flags.get("USE_EMA_FILTER", False) else "DISABLED"
    print(f"?? EMA-5 Trend Filter: {ema_status}")
    print("=" * 80)
    
    main()