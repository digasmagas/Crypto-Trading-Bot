# ===========================================================================================
# CRYPTOCURRENCY TRADING BOT - BEGINNER'S GUIDE
# ===========================================================================================
# This bot automatically trades multiple cryptocurrency pairs using the Kraken exchange API
# 
# KEY CONCEPTS FOR BEGINNERS:
# - DCA (Dollar Cost Averaging): Buying small amounts over time to reduce risk
# - RSI (Relative Strength Index): Indicator that shows if a coin is oversold (good to buy)
# - Stop-loss: Automatically sells if price drops too much to limit losses
# - Trailing stop: Follows price up and sells if it drops from the highest point
# 
# HOW IT WORKS:
# 1. Monitors prices of multiple cryptocurrencies (BTC, ETH, LTC, etc.)
# 2. Uses RSI to identify when coins are oversold (good buying opportunities)
# 3. Buys coins in small amounts when they're cheap (DCA strategy)
# 4. Sells coins when they become profitable or to prevent big losses
# 5. All trades are logged and wallet state is saved automatically
# ===========================================================================================

# Import required libraries (these give us extra functionality)
import requests  # For making HTTP requests to fetch live price data from Kraken exchange
import random
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time      # For adding delays between operations (prevents spamming the API)
from datetime import datetime, date, timedelta  # For creating timestamps and tracking dates
import json      # For reading/writing data to files in JSON format
import os        # For checking if files exist and managing file paths
import numpy as np  # For advanced mathematical calculations (statistics, RSI, etc.)
import sys       # For terminal capability checks (optional colored console cues)

# ===========================================================================================
# UTILITY FUNCTIONS - Helper functions used throughout the program
# ===========================================================================================

def format_price(price):
    """
    Formats price display based on the coin's value.
    - Cheap coins (under $10): Shows 5 decimal places ($0.00123)
    - Expensive coins ($10+): Shows 2 decimal places ($99.99)
    This makes prices easier to read regardless of the coin's value.
    """
    return f"${price:.5f}" if price < 10 else f"${price:.2f}"

def format_percentage(percentage):
    """
    Formats percentage values consistently with + or - sign.
    Example: +5.25% or -3.10%
    This helps quickly see if we're making or losing money.
    """
    return f"{percentage:+.2f}%"

def get_timestamp():
    """
    Creates a consistent timestamp format for all log entries.
    Returns format like: 2024-01-15 14:30:25
    This helps track when trades and events happened.
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_portfolio_totals(wallet, live_prices):
    """
    Returns (total_portfolio_value, total_coin_value).
    total = cash + sum(coin_balance * live_price).
    """
    coin_value = 0.0
    for s in TRADING_PAIRS:
        coin_value += wallet["assets"][s]["coin_balance"] * live_prices.get(s, 0.0)
    total = wallet["cash_balance"] + coin_value
    return total, coin_value

# ===========================================================================================
# CONFIGURATION CONSTANTS - Settings that control how the bot behaves
# ===========================================================================================

# File names where the bot stores important data
WALLET_FILE = "wallet.json"  # Stores our cash balance, coin holdings, and trading history
CONFIG_FILE = "config.txt"   # Stores manual override commands (force buy/sell)
PRICE_HISTORY_FILE = "price_history.json"  # Stores price history for RSI calculations

# Dictionary that defines all the cryptocurrencies we want to trade
# Each coin has specific settings for the Kraken exchange
TRADING_PAIRS = {
    "BTC": {  # Bitcoin
        "kraken_pair": "XXBTZUSD",  # Kraken's specific ticker symbol for BTC/USD
        "quote_symbol": "USD",      # We're trading against US Dollars
        "TRADING_ACTIVE": True      # Enable/disable trading for this coin
    },
    "ETH": {  # Ethereum
        "kraken_pair": "XETHZUSD",  # Kraken's ticker for ETH/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "LTC": {  # Litecoin
        "kraken_pair": "XLTCZUSD",  # Kraken's ticker for LTC/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "SOL": {  # Solana
        "kraken_pair": "SOLUSD",    # Kraken's ticker for SOL/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "CRO": {  # Crypto.com Coin
        "kraken_pair": "CROUSD",    # Updated to standard format
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "DOGE": {  # Dogecoin
        "kraken_pair": "XDGUSD",    # Kraken's ticker for DOGE/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "XRP": {  # Ripple
        "kraken_pair": "XXRPZUSD",  # Kraken's ticker for XRP/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "LINK": {  # Chainlink
        "kraken_pair": "LINKUSD",   # Kraken's ticker for LINK/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "ADA": {  # Cardano
        "kraken_pair": "ADAUSD",    # Kraken's ticker for ADA/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "AVAX": {  # Avalanche - ADDED
        "kraken_pair": "AVAXUSD",   # Kraken's ticker for AVAX/USD
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True      # Enable trading for AVAX
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# Add 6 more pairs (ensure no duplicate keys exist above)
# ─────────────────────────────────────────────────────────────────────────────
TRADING_PAIRS.update({
    "DOT": {  # Polkadot
        "kraken_pair": "DOTUSD",
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "ATOM": {  # Cosmos
        "kraken_pair": "ATOMUSD",
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "ARB": {  # Arbitrum
        "kraken_pair": "ARBUSD",
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "OP": {  # Optimism
        "kraken_pair": "OPUSD",
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "SUI": {  # Sui
        "kraken_pair": "SUIUSD",
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
    "TON": {  # Toncoin
        "kraken_pair": "TONUSD",
        "quote_symbol": "USD",
        "TRADING_ACTIVE": True
    },
})

# Trading behavior settings
MAX_DCA_BUYS = 5  # Maximum number of times we'll buy the same coin before requiring a sell
LAUNCH_BALANCE = 10000.0  # Starting amount of cash in USD ($10,000)
TRADING_FEE_PCT = 0.0026  # Kraken's trading fee (0.26% per trade)

# Minimum free-cash ratio required to allow the 5th DCA buy
FIFTH_DCA_MIN_CASH_RATIO = 0.20  # 20%

# RSI and timing settings - UPDATED to calculate RSI every loop
MIN_PROFIT_THRESHOLD = 0.015  # Minimum 1.5% profit before considering any sell (covers fees + small profit)
RSI_PEAK_THRESHOLD = 80  # Lowered from 85 to 80 for more reasonable RSI peak selling
MIN_BUY_COOLDOWN_SECS = 15 * 60  # 15 minutes between buys for same coin

# Storage for recent price data (used to calculate RSI indicator)
recent_prices = {symbol: [] for symbol in TRADING_PAIRS}  # Creates empty list for each coin

# Storage for last RSI values to track crossovers
last_rsi_values = {symbol: None for symbol in TRADING_PAIRS}  # Track previous RSI values

# Price caching system to reduce API calls and improve performance
price_cache = {}  # Stores recently fetched prices to avoid repeated API calls
CACHE_DURATION = 10  # How long to keep cached prices (10 seconds)
API_CALL_DELAY = 0.3  # Wait time between API calls (prevents rate limiting)

# Risk management settings
STOP_LOSS_PCT = 0.05  # Sell if price drops 5% below our average buy price

# Initialize log files (clear them when bot starts)
open("trade_log.txt", "w", encoding="utf-8").close()  # Main trading activity log
open("dev_log.txt", "w", encoding="utf-8").close()    # Technical/debugging log

# ===========================================================================================
# LOGGING FUNCTIONS - Record important events and trades
# ===========================================================================================

def log_to_file(message):
    """
    Writes important trading events to the main log file.
    This includes all buy/sell transactions and major events.
    Beginners can check this file to see what the bot is doing.
    """
    try:
        with open("trade_log.txt", "a", encoding="utf-8") as f:  # 'a' means append mode
            f.write(f"{message}\n")  # Write the message and add a new line
    except Exception as log_err:
        print(f"Logging failed: {log_err}")  # If logging fails, at least print to console

def dev_log(message):
    """
    Writes technical information to the developer log.
    This includes API calls, calculations, and debugging info.
    Advanced users can check this for detailed bot behavior.
    """
    timestamp = get_timestamp()  # Get current time
    try:
        with open("dev_log.txt", "a", encoding="utf-8") as f:  # Append to dev log
            f.write(f"[{timestamp}] {message}\n")  # Include timestamp with every entry
    except Exception as log_err:
        print(f"Dev logging failed: {log_err}")

# ─────────────────────────────────────────────────────────────────────────────
# DEV LOG CUES — emojis/tags for unusual events (+ optional console color)
# ─────────────────────────────────────────────────────────────────────────────
ANSI = {
    "RESET": "\033[0m",
    "RED": "\033[91m",
    "GREEN": "\033[92m",
    "YELLOW": "\033[93m",
    "BLUE": "\033[94m",
    "MAGENTA": "\033[95m",
    "CYAN": "\033[96m",
}

_MARK = {
    "ALERT": ("🚨", ANSI["MAGENTA"]),
    "BLOCK": ("🛑", ANSI["RED"]),
    "BUY":   ("🟢", ANSI["GREEN"]),
    "SELL":  ("🔴", ANSI["RED"]),
    "STOP":  ("⚠️", ANSI["YELLOW"]),
    "TRAIL": ("🟠", ANSI["YELLOW"]),
    "RSI":   ("🔵", ANSI["BLUE"]),
    "INFO":  ("ℹ️", ANSI["CYAN"]),
}

def dev_mark(kind: str, message: str, to_console: bool = True):
    """
    Write a decorated line to dev_log and (optionally) print a colored cue.
    `kind` one of: ALERT, BLOCK, BUY, SELL, STOP, TRAIL, RSI, INFO.
    """
    kind = kind.upper()
    emoji, color = _MARK.get(kind, _MARK["INFO"])
    # File stays plain-text but clearly marked
    dev_log(f"{emoji} [{kind}] {message}")

    # Console color only if running interactively
    if to_console and sys.stdout.isatty():
        try:
            print(f"{color}{emoji} [{kind}] {message}{ANSI['RESET']}")
        except Exception:
            # Fall back silently if terminal doesn't support ANSI
            print(f"{emoji} [{kind}] {message}")

# ===========================================================================================
# WALLET MANAGEMENT - Handle saving/loading our money and coin holdings
# ===========================================================================================

def load_wallet():
    """
    Loads our wallet data from file, or creates a new wallet if none exists.
    
    The wallet contains:
    - cash_balance: How much USD we have available
    - assets: For each coin, tracks our holdings and trading history
    
    If this is the first time running the bot, it creates a new wallet
    with the starting balance and empty coin holdings.
    """
    if os.path.exists(WALLET_FILE):  # Check if wallet file already exists
        try:
            # Try to load existing wallet from file
            with open(WALLET_FILE, "r", encoding="utf-8") as f:
                wallet = json.load(f)  # Parse JSON data into Python dictionary
            
            # Check if wallet is missing the assets section (old format)
            if "assets" not in wallet:
                # Create assets section for all trading pairs
                assets = {}
                for symbol in TRADING_PAIRS:
                    assets[symbol] = {
                        "coin_balance": 0.0,          # How many coins we own
                        "buy_threshold": None,        # Price level that triggers a buy
                        "dca_count": 0,              # How many DCA buys we've made
                        "average_buy_price": 0.0,    # Average price we paid for our coins
                        "highest_price_since_buy": 0.0,  # Highest price seen since buying
                        "trailing_active": False,    # Whether trailing stop-loss is active
                        "trailing_high": 0.0,       # Highest price for trailing stop
                        "skip_sell_this_loop": False # Prevent selling immediately after buying
                    }
                # Rebuild wallet with new format
                wallet = {
                    "cash_balance": LAUNCH_BALANCE,
                    "assets": assets
                }
            
            # Ensure all required fields exist for each trading pair
            added = False  # Track if we added any new fields
            for symbol in TRADING_PAIRS:
                # If this coin doesn't exist in wallet, add it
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
                        "buy_threshold_source": "auto",  # How the threshold was set
                        "skip_buy_this_loop": False,     # Prevent multiple buys in one loop
                        "stop_loss_price": None,         # Price that triggers stop-loss
                        "last_buy_ts": 0                 # Last buy timestamp for cooldown
                    }
                    added = True
                
                # Add any missing fields to existing coins (for upgrades)
                if "trailing_active" not in wallet["assets"][symbol]:
                    wallet["assets"][symbol]["trailing_active"] = False
                if "trailing_high" not in wallet["assets"][symbol]:
                    wallet["assets"][symbol]["trailing_high"] = 0.0
                if "skip_sell_this_loop" not in wallet["assets"][symbol]:
                    wallet["assets"][symbol]["skip_sell_this_loop"] = False
                if "last_buy_ts" not in wallet["assets"][symbol]:
                    wallet["assets"][symbol]["last_buy_ts"] = 0
                    added = True
            
            # If we added anything, save the updated wallet
            if added:
                save_wallet(wallet)
            return wallet  # Return the loaded and possibly upgraded wallet
            
        except Exception as e:
            dev_log(f"Failed to load wallet.json: {e}")  # Log any errors
    
    # If no wallet file exists, create a brand new wallet
    assets = {}
    for symbol in TRADING_PAIRS:
        assets[symbol] = {
            "coin_balance": 0.0,             # Start with no coins
            "buy_threshold": None,           # No buy threshold set yet
            "dca_count": 0,                 # No DCA buys yet
            "average_buy_price": 0.0,       # No average price yet
            "highest_price_since_buy": 0.0, # No price tracking yet
            "trailing_active": False,       # No trailing stop active
            "trailing_high": 0.0,          # No trailing high set
            "skip_sell_this_loop": False,   # No trade restrictions
            "buy_threshold_source": "auto", # Will be set automatically
            "skip_buy_this_loop": False,    # No buy restrictions
            "stop_loss_price": None,        # No stop-loss set yet
            "last_buy_ts": 0                # No previous buys yet
        }
    
    # Create new wallet structure
    wallet = {
        "cash_balance": LAUNCH_BALANCE,  # Start with our initial cash
        "assets": assets                 # Add all coin tracking data
    }
    
    # Save the new wallet to disk
    save_wallet(wallet)
    print(f"Created new wallet.json with ${LAUNCH_BALANCE} starting balance")
    return wallet  # Return the new wallet

def save_wallet(wallet):
    """
    Saves the current wallet state to file.
    This happens after every trade to make sure we don't lose data.
    The wallet is saved in JSON format so it's human-readable.
    """
    try:
        with open(WALLET_FILE, "w", encoding="utf-8") as f:  # Open for writing
            json.dump(wallet, f, indent=2)  # Write with nice formatting
    except Exception as e:
        dev_log(f"Failed to save wallet.json: {e}")  # Log any save errors

# ─────────────────────────────────────────────────────────────────────────────
# Helper: print any list of lines as two columns × N rows
# ─────────────────────────────────────────────────────────────────────────────
def print_in_two_columns(lines, rows=8, col_width=42):
    """
    Print up to 2*rows items in two columns (left/right).
    Left column: lines[0:rows]; Right column: lines[rows:rows*2].
    Pads shorter columns so we always print exactly `rows` rows.
    Includes a vertical separator between columns for better readability.
    """
    left = lines[:rows]
    right = lines[rows:rows*2]
    left += [""] * (rows - len(left))
    right += [""] * (rows - len(right))
    for i in range(rows):
        print(f"{left[i]:<{col_width}} | {right[i]}")

# ===========================================================================================
# CONFIGURATION READING - Read manual override commands
# ===========================================================================================

def read_thresholds():
    """
    Reads the config.txt file for manual trading commands and configuration settings.
    
    Supported commands:
    - BTC_FORCE_BUY_THRESHOLD=50000  (Buy BTC when price hits $50,000)
    - BTC_FORCE_SELL=TRUE           (Sell all BTC immediately)
    - USE_EMA_FILTER=TRUE           (Enable EMA-5 reversal confirmation)
    
    Also supports legacy format with typos for backward compatibility.
    Any malformed lines are logged and ignored.
    """
    force_buy = {}    # Will store force buy price thresholds
    force_sell = {}   # Will store force sell flags
    config_flags = {} # Will store configuration flags like EMA filter
    
    # Default config values
    config_flags["USE_EMA_FILTER"] = False  # Default to disabled for backward compatibility
    
    try:
        # Try to read the config file
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()  # Read all lines into a list
        
        # Process each line in the config file
        for line in lines:
            original_line = line.strip()  # Keep original for logging
            line = original_line
            
            # Skip empty lines, comments, and lines without '='
            if not line or line.startswith("#") or "=" not in line:
                continue
            
            # Split line into key and value parts
            key, value = line.split("=", 1)  # Split only on first = in case value contains =
            key = key.strip()    # Remove extra whitespace
            value = value.strip()
            
            # Check for configuration flags
            if key == "USE_EMA_FILTER":
                config_flags["USE_EMA_FILTER"] = value.upper() == "TRUE"
                dev_log(f"EMA Filter setting: {config_flags['USE_EMA_FILTER']}")
                continue
            
            # Check each trading pair for matching commands
            for symbol in TRADING_PAIRS:
                # Handle both correct and legacy typo formats for force buy threshold
                force_buy_patterns = [
                    f"{symbol}_FORCE_BUY_THRESHOLD",  # Correct format
                    f"{symbol}_FORCE_BUY_THRESHOL",   # Legacy typo format
                    f"{symbol}_BUY_THRESHOLD",        # Alternative format
                    f"{symbol}_BUY_THRESHOL"          # Legacy typo alternative
                ]
                
                if key in force_buy_patterns:
                    try:
                        force_buy[symbol] = float(value)  # Convert to number
                        dev_log(f"Force buy threshold set for {symbol}: {value}")
                    except ValueError:
                        dev_log(f"Invalid force buy value: {original_line}")
                    break  # Found a match, no need to check other patterns
                
                # Handle both correct and legacy typo formats for force sell
                force_sell_patterns = [
                    f"{symbol}_FORCE_SELL",  # Correct format
                    f"{symbol}_FORCE_SEL"    # Legacy typo format
                ]
                
                if key in force_sell_patterns:
                    force_sell[symbol] = value.upper() == "TRUE"
                    dev_log(f"Force sell set for {symbol}: {value.upper() == 'TRUE'}")
                    break  # Found a match, no need to check other patterns
    
    except FileNotFoundError:
        dev_log("Config file not found - using default settings")
    except Exception as e:
        dev_log(f"Error reading config.txt: {e}")
    
    return force_buy, force_sell, config_flags  # Return all three dictionaries

# ===========================================================================================
# API HEALTH CHECKING - Test connection to Kraken exchange
# ===========================================================================================

def diagnose_api_health():
    """
    Runs a quick health pass:
    1) Kraken system status
    2) Ticker for each configured pair (key-agnostic parse)
    3) Per-pair circuit status summary
    """
    print("🔍 Diagnosing API health for all trading pairs...")
    dev_log("Starting API health check")
    session = get_http_session()

    # 1) System status
    sys_ok = kraken_system_ok(session)
    if sys_ok:
        print("✅ Kraken system status: ONLINE/ACCEPTING (or limited post/cancel only)")
    else:
        print("⚠️ Kraken system status: not fully online or check failed — trading may be degraded")

    # 2) Per-pair probe (non-fatal)
    for symbol, pair_info in TRADING_PAIRS.items():
        if not pair_info.get("TRADING_ACTIVE", True):
            print(f"⏸️  {symbol}: inactive by config")
            continue

        if _pair_is_disabled(symbol):
            print(f"🛑 {symbol}: circuit open — temporarily paused")
            continue

        ticker_key = pair_info.get("kraken_pair")
        url = TICKER_URL_TPL.format(pair=ticker_key)
        try:
            t0 = time.time()
            resp = session.get(url, timeout=10)
            latency_ms = (time.time() - t0) * 1000.0
            if resp.status_code != 200:
                print(f"❌ {symbol}: HTTP {resp.status_code}")
                _record_pair_failure(symbol)
                continue

            data = resp.json()
            if data.get("error"):
                print(f"❌ {symbol}: API error {data['error']}")
                _record_pair_failure(symbol)
                continue

            price = parse_ticker_close(data)
            if price > 0:
                speed = f"{latency_ms:.0f}ms"
                warn = " ⚠️" if latency_ms > API_HEALTH_LATENCY_WARN_MS else ""
                print(f"✅ {symbol}: {format_price(price)} ({speed}){warn}")
                _record_pair_success(symbol)
            else:
                print(f"⚠️ {symbol}: no valid price in payload")
                _record_pair_failure(symbol)

        except Exception as e:
            print(f"❌ {symbol}: Exception - {e}")
            _record_pair_failure(symbol)

        time.sleep(0.1)

    # 3) Report any paused pairs
    paused = [s for s in TRADING_PAIRS if _pair_is_disabled(s)]
    if paused:
        print(f"🧯 Paused by circuit: {', '.join(paused)} (auto-resume in ~{PAIR_CIRCUIT_RESET_SECS}s)")
    print("🔍 API health check completed\n")
    dev_log("API health check completed")

# ===========================================================================================
# PRICE CACHING SYSTEM - Manage cached price data to reduce API calls
# ===========================================================================================

def cleanup_price_cache():
    """
    Removes old entries from the price cache to prevent memory buildup.
    
    The price cache stores recent prices to avoid repeated API calls.
    This function removes entries older than 3x the cache duration
    to keep memory usage reasonable.
    """
    current_time = time.time()
    expired_keys = []  # List of cache entries to remove
    
    # Find expired cache entries
    for symbol, (price, cached_time) in price_cache.items():
        # If entry is older than 3x cache duration, mark for removal
        if current_time - cached_time > CACHE_DURATION * 3:
            expired_keys.append(symbol)
    
    # Remove expired entries
    for key in expired_keys:
        del price_cache[key]
        dev_log(f"Removed expired cache entry for {key}")
    
    # Log cleanup activity if any entries were removed
    if expired_keys:
        dev_log(f"Cache cleanup: removed {len(expired_keys)} expired entries")

# ===========================================================================================
# PRICE HISTORY MANAGEMENT - Save/load historical price data for RSI calculations
# ===========================================================================================

def save_price_history(recent_prices):
    """
    Saves price history to file for persistence between bot sessions.
    
    Price history is needed to calculate RSI (Relative Strength Index).
    By saving it to file, the bot can resume RSI calculations even
    after being restarted.
    """
    try:
        with open("price_history.json", "w", encoding="utf-8") as f:
            json.dump(recent_prices, f, indent=2)  # Save with nice formatting
        dev_log("Price history saved successfully")
    except Exception as e:
        dev_log(f"Failed to save price history: {e}")

def load_price_history():
    """
    Loads price history from file to maintain RSI calculations between sessions.
    
    If no price history file exists (first run), creates empty lists
    for each trading pair. The lists will be filled as the bot runs.
    """
    try:
        if os.path.exists("price_history.json"):
            with open("price_history.json", "r", encoding="utf-8") as f:
                loaded_prices = json.load(f)
            dev_log("Price history loaded successfully")
            return loaded_prices
        else:
            dev_log("No price history file found, starting fresh")
            # Create empty price lists for each coin
            return {symbol: [] for symbol in TRADING_PAIRS}
    except Exception as e:
        dev_log(f"Failed to load price history: {e}")
        # If loading fails, start with empty lists
        return {symbol: [] for symbol in TRADING_PAIRS}

# ===========================================================================================
# STARTUP INITIALIZATION - Load data and check systems at bot startup
# ===========================================================================================

# Load wallet data (our cash and coin holdings)
wallet = load_wallet()

# Load price history for RSI calculations
recent_prices = load_price_history()

# Ensure price history includes all current trading pairs (including new ones)
for symbol in TRADING_PAIRS:
    if symbol not in recent_prices:
        recent_prices[symbol] = []
        dev_log(f"Added missing price history for {symbol}")

# Ensure last RSI values tracking includes all current trading pairs (including new ones)
for symbol in TRADING_PAIRS:
    if symbol not in last_rsi_values:
        last_rsi_values[symbol] = None
        dev_log(f"Added missing RSI tracking for {symbol}")

# Save updated price history and RSI tracking for new coins
save_price_history(recent_prices)

# Ensure wallet file exists on disk
if not os.path.exists(WALLET_FILE):
    save_wallet(wallet)
    print(f"Created new wallet.json with ${LAUNCH_BALANCE} starting balance")

# Load any manual override commands from config file
force_buy, force_sell, config_flags = read_thresholds()

# ===========================================================================================
# HTTP SESSION (connection reuse + retries) & PRICE FETCHING
# ===========================================================================================

HTTP_TIMEOUT = 15
DEFAULT_HEADERS = {
    'User-Agent': 'TradingBot/1.0 (Kraken fetcher) Python requests',
    'Accept': 'application/json',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive',
}
_http_session = requests.Session()
_http_session.headers.update(DEFAULT_HEADERS)
_retry = Retry(
    total=3,
    backoff_factor=0.75,                    # 0.75s, 1.5s, 3.0s...
    status_forcelist=(429, 500, 502, 503, 504),
    allowed_methods=("GET",)
)
_adapter = HTTPAdapter(max_retries=_retry)
_http_session.mount("https://", _adapter)
_http_session.mount("http://", _adapter)

# ─────────────────────────────────────────────────────────────────────────────
# Kraken API constants + health helpers
# ─────────────────────────────────────────────────────────────────────────────
KRAKEN_BASE = "https://api.kraken.com/0/public"
SYSTEM_STATUS_URL = f"{KRAKEN_BASE}/SystemStatus"
TICKER_URL_TPL = f"{KRAKEN_BASE}/Ticker?pair={{pair}}"

# Health policy
API_HEALTH_LATENCY_WARN_MS = 1200     # warn if slower than this
API_TICKER_MAX_RETRIES = 2            # additional to session retry
PAIR_CIRCUIT_BREAK_THRESHOLD = 4      # consecutive failures before pausing
PAIR_CIRCUIT_RESET_SECS = 300         # pause 5 minutes

# Track per-pair transient health
_pair_health = {sym: {"fails": 0, "disabled_until": 0} for sym in TRADING_PAIRS}

def _pair_is_disabled(symbol: str) -> bool:
    now = time.time()
    info = _pair_health.get(symbol, {})
    return now < info.get("disabled_until", 0)

def _record_pair_failure(symbol: str):
    info = _pair_health.setdefault(symbol, {"fails": 0, "disabled_until": 0})
    info["fails"] = info.get("fails", 0) + 1
    if info["fails"] >= PAIR_CIRCUIT_BREAK_THRESHOLD:
        info["disabled_until"] = time.time() + PAIR_CIRCUIT_RESET_SECS
        dev_mark("BLOCK", f"{symbol} circuit OPEN — pausing for {PAIR_CIRCUIT_RESET_SECS}s")
        info["fails"] = 0  # reset counter after opening the circuit
    _pair_health[symbol] = info

def _record_pair_success(symbol: str):
    info = _pair_health.setdefault(symbol, {"fails": 0, "disabled_until": 0})
    info["fails"] = 0
    info["disabled_until"] = 0

def get_http_session():
    return _http_session

def kraken_system_ok(session=None) -> bool:
    """
    Check Kraken system status before making per-pair calls.
    Return True if online/operational, otherwise False.
    """
    session = session or get_http_session()
    try:
        resp = session.get(SYSTEM_STATUS_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        if data.get("error"):
            dev_log(f"SystemStatus error: {data['error']}")
            return False
        status = (data.get("result", {}) or {}).get("status", "").lower()
        # Expected statuses: 'online', 'cancel_only', 'post_only', 'maintenance'
        if status in ("online", "post_only", "cancel_only"):
            return True
        dev_log(f"Kraken status not fully online: {status}")
        return False
    except Exception as e:
        dev_log(f"SystemStatus check failed: {e}")
        return False

def _is_number(x) -> bool:
    try:
        float(x)
        return True
    except Exception:
        return False

def parse_ticker_close(data: dict) -> float:
    """
    Kraken returns 'result' as { <unknown_key>: { 'c': [<last_trade_price>, ...], ... }, ... }.
    We don't care what the key is; take the FIRST ticker payload that has a valid 'c' price.
    Return float price or 0.0 if unusable.
    """
    result = data.get("result", {})
    if not result:
        return 0.0
    # Take the first ticker payload with 'c'
    for _k, payload in result.items():
        if isinstance(payload, dict):
            c = payload.get("c")
            if isinstance(c, list) and c and _is_number(c[0]):
                try:
                    price = float(c[0])
                    if price > 0:
                        return price
                except Exception:
                    pass
    return 0.0

def fetch_live_price(symbol, pair_info, max_retries=2, session=None):
    """
    Fetches the current market price for a cryptocurrency from Kraken with:
    - Freshness-aware cache
    - Key-agnostic parsing of Kraken 'result'
    - Latency logging + numeric validation
    - Per-pair mini circuit breaker to avoid hammering bad pairs
    """
    # Circuit breaker check
    if _pair_is_disabled(symbol):
        dev_log(f"{symbol} fetch skipped — pair circuit open")
        # Best-effort: return cached if any
        if symbol in price_cache:
            return price_cache[symbol][0]
        return 0.0

    # Cache check
    now = time.time()
    if symbol in price_cache:
        cached_price, ts = price_cache[symbol]
        if (now - ts) < CACHE_DURATION and cached_price > 0:
            return cached_price

    session = session or get_http_session()
    ticker_key = pair_info.get("kraken_pair")

    # Try a couple of times on network errors; the Session already retries idempotent GETs.
    for attempt in range(max_retries + 1):
        url = TICKER_URL_TPL.format(pair=ticker_key)
        t0 = time.time()
        try:
            resp = session.get(url, timeout=HTTP_TIMEOUT)
            latency_ms = (time.time() - t0) * 1000.0
            if latency_ms > API_HEALTH_LATENCY_WARN_MS:
                dev_log(f"{symbol} Ticker latency high: {latency_ms:.0f}ms")

            resp.raise_for_status()
            data = resp.json()

            if data.get("error"):
                dev_log(f"{symbol} Kraken error: {data['error']}")
                _record_pair_failure(symbol)
                break  # key errors won't fix via retry

            price = parse_ticker_close(data)
            if price <= 0:
                dev_log(f"{symbol} invalid/zero price from ticker payload")
                _record_pair_failure(symbol)
            else:
                price_cache[symbol] = (price, time.time())
                _record_pair_success(symbol)
                return price

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            dev_log(f"{symbol} network issue: {e} (attempt {attempt+1}/{max_retries+1})")
            if attempt < max_retries:
                # jittered backoff
                delay = min(3.0, 0.75 * (2 ** attempt)) + random.uniform(0.0, 0.25)
                time.sleep(delay)
                continue
        except requests.exceptions.HTTPError as e:
            dev_log(f"{symbol} HTTP {getattr(e.response,'status_code', '???')}: {e}")
            _record_pair_failure(symbol)
            break
        except Exception as e:
            dev_log(f"{symbol} unexpected ticker exception: {e}")
            _record_pair_failure(symbol)
            break

    # Fallback to (possibly stale) cache
    if symbol in price_cache and price_cache[symbol][0] > 0:
        cached_price, ts = price_cache[symbol]
        dev_log(f"{symbol} using stale cache: {cached_price} (age {now - ts:.0f}s)")
        return cached_price

    return 0.0

# ===========================================================================================
# TRADE EXECUTION FUNCTIONS - Handle buying and selling
# ===========================================================================================

def perform_buy(symbol, asset, price, wallet, live_prices, rsi):
    """
    Executes a buy order for a cryptocurrency.
    
    This function implements Dollar Cost Averaging (DCA) strategy:
    1. Calculates how much to buy based on RSI and market conditions
    2. Deducts trading fees from the purchase
    3. Updates our coin balance and average buy price
    4. Sets up stop-loss and new buy thresholds
    5. Logs the transaction for tracking
    
    UPDATED: More conservative buy sizing to prevent fund depletion
    """
    # Get current state information
    coin_balance = asset["coin_balance"]        # How many coins we currently own
    avg_buy_price = asset["average_buy_price"]  # Average price we paid for our coins
    dca_count = asset["dca_count"]             # How many DCA buys we've made
    cash_balance = wallet["cash_balance"]       # How much cash we have available
    
    # Calculate total portfolio value (cash + all coin holdings)
    total_wallet_value = cash_balance + sum(
        wallet["assets"][s]["coin_balance"] * live_prices.get(s, 0)
        for s in TRADING_PAIRS
    )
    
    # CONSERVATIVE BUY SIZING: Much more reasonable position sizes
    market_sentiment = get_market_sentiment()  # Check overall market state
    
    if rsi is not None:  # If we have RSI data, use it to size the buy
        if rsi < 20:
            buy_pct = 0.08   # Very oversold - use 8% of portfolio (was 20%!)
        elif rsi < 25:
            buy_pct = 0.06   # Heavily oversold - use 6% of portfolio (was 15%!)
        elif rsi < 30:
            buy_pct = 0.04   # Oversold - use 4% of portfolio (was 10%!)
        else:
            buy_pct = 0.02   # Not oversold - use 2% of portfolio (was 5%!)
    else:
        buy_pct = 0.03   # No RSI data available - be conservative with 3% (was 5%!)

    # MODERATE SENTIMENT ADJUSTMENT: Reduced panic buying multiplier
    if market_sentiment == "PANIC_BUY":
        buy_pct *= 1.25  # Increase by only 25% during panic (was 50%!)
        # Maximum possible buy is now 10% (8% × 1.25) instead of 30%!
        dev_log(f"Market sentiment is PANIC_BUY, increasing buy percentage to {buy_pct:.2%}")
    
    # Calculate actual dollar amount to spend (don't spend more cash than we have)
    buy_amount_usd = min(total_wallet_value * buy_pct, cash_balance)
    
    # ADDITIONAL SAFETY: Never spend more than 12% of portfolio in one trade
    max_single_trade = total_wallet_value * 0.12
    if buy_amount_usd > max_single_trade:
        buy_amount_usd = max_single_trade
        buy_pct = max_single_trade / total_wallet_value
        dev_log(f"{symbol} BUY capped at 12% of portfolio for safety: ${buy_amount_usd:.2f}")
    
    # Check if we have enough money to make the purchase
    if buy_amount_usd <= 0:
        dev_log(f"{symbol} BUY aborted: insufficient funds (${buy_amount_usd:.2f})")
        return False
    
    # EXECUTE THE PURCHASE
    # Calculate how many coins we'll get after trading fees
    coin_bought = (buy_amount_usd / price) * (1 - TRADING_FEE_PCT)
    asset["coin_balance"] += coin_bought  # Add new coins to our holdings
    wallet["cash_balance"] -= buy_amount_usd  # Deduct cash spent
    
    # UPDATE AVERAGE BUY PRICE (important for profit/loss calculations)
    if avg_buy_price == 0.0 or coin_balance == 0.0:
        # This is our first buy for this coin
        asset["average_buy_price"] = price
    else:
        # Calculate weighted average of old and new purchases
        total_coins = coin_balance + coin_bought
        asset["average_buy_price"] = ((avg_buy_price * coin_balance) + (price * coin_bought)) / total_coins
    
    # Update DCA count (how many times we've bought this coin)
    asset["dca_count"] += 1
    
    # Set up stop-loss protection based on our average buy price (with current price for precision)
    update_stop_loss_price(asset, wallet, symbol, price)
    
    # Record buy timestamp for cooldown tracking
    asset["last_buy_ts"] = int(time.time())
    
    # LOGGING AND DISPLAY
    price_display = format_price(price)  # Format price for display
    buy_amount_display = f"${buy_amount_usd:.2f}"
    
    # Create detailed buy message
    msg = f"[{get_timestamp()}] 🟢 {symbol} BUY: Bought {coin_bought:.6f} {symbol} at {price_display} using {buy_amount_display} ({buy_pct*100:.1f}% of wallet) [DCA {asset['dca_count']}/{MAX_DCA_BUYS}]"
    print(msg)        # Display to user
    log_to_file(msg)  # Save to log file
    
    # SET NEW BUY THRESHOLD (when to buy more of this coin)
    # Set threshold 1% below current price to catch small dips
    asset["buy_threshold"] = round(price * 0.99, 5 if price < 10 else 2)
    asset["buy_threshold_source"] = "auto"  # Mark as automatically set
    
    # PREVENT IMMEDIATE TRADING (avoid rapid buy/sell cycles)
    asset["skip_sell_this_loop"] = True  # Don't sell immediately after buying
    asset["skip_buy_this_loop"] = True   # Don't buy again this loop
    
    # Save updated wallet state to disk
    save_wallet(wallet)
    
    # LOG TECHNICAL DETAILS
    threshold_display = format_price(asset['buy_threshold'])
    avg_buy_display = format_price(asset['average_buy_price'])
    
    dev_mark("BUY", f"{symbol} executed — DCA {asset['dca_count']}/{MAX_DCA_BUYS}, "
                    f"new_thresh {threshold_display}, avg_buy {avg_buy_display}, "
                    f"stop_loss ${asset.get('stop_loss_price', 'None')}")

    return True  # Indicate that a buy transaction occurred

def perform_sell(symbol, asset, price, wallet, sell_type, live_prices, rsi):
    """
    Executes a sell order for a cryptocurrency with FEE-AWARE profit calculations.
    
    This function handles all types of selling:
    - Force sells (manual override)
    - Stop-loss sells (prevent big losses)
    - Trailing stop sells (lock in profits)
    - RSI peak sells (take profits at extreme overbought levels)
    - DCA exit sells (secure gains after maximum DCA buys)
    - Regular profit-taking sells
    
    IMPORTANT: Now shows REAL profit after accounting for trading fees!
    
    After selling, it resets all tracking data and sets a smart
    re-entry threshold based on market conditions.
    """
    coin_balance = asset["coin_balance"]
    
    # Safety check - make sure we have coins to sell and valid price
    if coin_balance <= 0 or price <= 0:
        dev_log(f"{symbol} SELL aborted: coin_balance={coin_balance}, price={price}")
        return False
    
    # Calculate how much USD we'll receive after trading fees
    usd_earned = coin_balance * price * (1 - TRADING_FEE_PCT)
    
    # CALCULATE REAL PROFIT AFTER ALL FEES
    # avg_buy_price is stored excluding fees (coins are net of buy fee).
    # True cost basis INCLUDING the buy fee is:
    #   cost_basis_incl_buy_fee = (avg_buy_price * coin_balance) / (1 - fee)
    avg_buy_price = asset["average_buy_price"]
    cost_basis_ex_fee = coin_balance * avg_buy_price
    cost_basis_incl_buy_fee = cost_basis_ex_fee / (1 - TRADING_FEE_PCT) if TRADING_FEE_PCT < 1 else cost_basis_ex_fee
    real_profit_after_fees = usd_earned - cost_basis_incl_buy_fee
    profit_percentage = (real_profit_after_fees / cost_basis_incl_buy_fee) * 100 if cost_basis_incl_buy_fee > 0 else 0
    
    # Determine sell type and appropriate emoji/message for different sell scenarios
    if sell_type == "force":
        emoji = "🚨"
        reason = "Force Sell"
    elif sell_type == "trailing":
        emoji = "🟠"
        reason = "Trailing Stop-Loss"
    elif sell_type == "stop_loss":
        emoji = "⚠️"
        reason = "Stop-Loss"
    elif sell_type == "rsi_peak":
        emoji = "🔵"
        reason = "RSI Peak Sell"  # RSI extremely high, taking profits
    elif sell_type == "dca_exit":
        emoji = "🟡"
        reason = "DCA Exit"      # Max DCA reached with profit
    else:
        emoji = "🔴"
        reason = "Sell"
    
    # Format price display (more decimals for cheap coins)
    price_display = f"${price:.5f}" if price < 10 else f"${price:.2f}"
    
    # Create detailed sell message with REAL profit after fees
    if real_profit_after_fees >= 0:
        profit_display = f"(+{profit_percentage:.2f}% after fees)"
    else:
        profit_display = f"({profit_percentage:.2f}% after fees)"
    
    msg = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {emoji} {symbol} {reason}: Sold {coin_balance:.6f} {symbol} at {price_display}, received ${usd_earned:.2f} {profit_display} [{reason}]"
    
    # EXECUTE THE SALE
    wallet["cash_balance"] += usd_earned  # Add proceeds to our cash
    
    # RESET ALL TRACKING DATA (we no longer own this coin)
    asset["coin_balance"] = 0.0              # No coins left
    asset["average_buy_price"] = 0.0         # Reset average price
    asset["dca_count"] = 0                   # Reset DCA count
    asset["highest_price_since_buy"] = 0.0   # Reset price tracking
    asset["trailing_active"] = False         # Disable trailing stop
    asset["trailing_high"] = 0.0            # Reset trailing high
    asset["stop_loss_price"] = None          # Clear stop-loss
    
    # SET SMART RE-ENTRY THRESHOLD
    # This determines when we'll consider buying this coin again
    smart_threshold = calculate_smart_reentry_threshold(price, rsi)
    if price < 10:
        asset["buy_threshold"] = round(smart_threshold, 5)  # More precision for cheap coins
    else:
        asset["buy_threshold"] = round(smart_threshold, 2)  # Standard precision
    
    asset["buy_threshold_source"] = "auto"  # Mark as automatically set
    
    # Record this sale for future reference
    wallet.setdefault("last_sell_price", {})[symbol] = price
    
    # LOGGING AND DISPLAY
    threshold_display = f"${asset['buy_threshold']:.5f}" if asset['buy_threshold'] < 10 else f"${asset['buy_threshold']:.2f}"
    
    dev_log(f"{symbol} {reason} executed at {price_display}, REAL profit after fees: {profit_percentage:.2f}%, BUY_THRESHOLD set to {threshold_display}")
    print(msg)        # Display to user
    log_to_file(msg)  # Save to log file
    
    # Save updated wallet state
    save_wallet(wallet)
    
    return True  # Indicate that a sell transaction occurred

# ===========================================================================================
# TRADE EXECUTION HANDLERS - Handle specific trading scenarios
# ===========================================================================================

def handle_force_sell(symbol, asset, price, wallet, live_prices, rsi):
    """
    Handles execution of force sell commands.
    
    Force sell commands are manual overrides that immediately sell all
    of the specified cryptocurrency, bypassing normal trading logic.
    
    This is useful for quickly liquidating positions if needed.
    """
    dev_log(f"{symbol} FORCE SELL triggered at price {format_price(price)}")
    
    if perform_sell(symbol, asset, price, wallet, "force", live_prices, rsi):
        asset["buy_threshold"] = price
        asset["buy_threshold_source"] = "force"
        save_wallet(wallet)
        return True, rsi  # Trade occurred
    
    return False, rsi

def handle_force_buy(symbol, asset, price, wallet, live_prices, rsi, force_buy):
    """
    Handles execution of force buy commands.
    
    Force buy commands allow manual intervention to purchase a cryptocurrency
    at a specified price, overriding normal trading conditions.
    
    This is useful for taking advantage of perceived mispricings or market inefficiencies.
    """
    dev_log(f"{symbol} FORCE BUY triggered at price {format_price(price)} (threshold: {format_price(force_buy[symbol])})")
    asset["skip_buy_this_loop"] = True
    
    if perform_buy(symbol, asset, price, wallet, live_prices, rsi):
        asset["buy_threshold"] = force_buy[symbol]
        asset["buy_threshold_source"] = "force"
        save_wallet(wallet)
        return True, rsi  # Trade occurred
    
    return False, rsi

def check_sell_conditions(symbol, asset, price, wallet, live_prices, rsi):
    """
    Checks and executes sell conditions with DYNAMIC PROFIT TARGETS.
    
    This function evaluates whether the current price has triggered
    any sell conditions and executes the appropriate sell action.
    
    NEW: Profit targets now scale with market volatility and holding time!
    
    Sell conditions include:
    - RSI peak sell: Dynamic profit target based on volatility (BUT NOT if trailing stop is active)
    - DCA max exit: Scaled profit target based on market conditions
    - Stop-loss trigger: Selling if price drops too much (emergency only)
    - Trailing stop trigger: Locks in profits but only if profitable after fees
    """
    coin_balance = asset["coin_balance"]
    avg_buy_price = asset["average_buy_price"]
    
    # If we don't own any coins or have no average buy price, nothing to sell
    if coin_balance <= 0 or avg_buy_price <= 0:
        return False
    
    # CALCULATE NET PROFIT AFTER TRADING FEES
    total_fee_impact = TRADING_FEE_PCT * 2  # Both buy and sell fees
    breakeven_price = avg_buy_price * (1 + total_fee_impact)  # Price needed to break even
    
    # Calculate actual profit percentage after fees
    if price > breakeven_price:
        profit_after_fees = ((price - breakeven_price) / avg_buy_price) * 100
    else:
        profit_after_fees = ((price - avg_buy_price) / avg_buy_price) * 100  # This will be negative
    
    # DYNAMIC PROFIT TARGETS based on market conditions
    market_sentiment = get_market_sentiment()
    volatility = calculate_current_volatility(symbol)
    
    # Adjust profit targets based on volatility and market conditions
    if volatility > 0.08:  # High volatility market
        min_rsi_profit = 1.0   # Lower target in volatile markets (1.0% after fees)
        min_dca_profit = 2.0   # Lower DCA target (2.0% after fees)
    elif market_sentiment == "PANIC_BUY":  # Market panic - take profits quickly
        min_rsi_profit = 1.2   # Slightly higher but still quick (1.2% after fees)
        min_dca_profit = 2.2   # Quick DCA exit (2.2% after fees)
    else:                        # Normal/low volatility market
        min_rsi_profit = MIN_PROFIT_THRESHOLD * 100  # Standard 1.5% after fees
        min_dca_profit = 2.8   # Higher target in stable markets (2.8% after fees)
    
    # ===============================
    # 🔺 RSI PEAK SELL CONDITION - DYNAMIC TARGET
    # NOTE: Do NOT take RSI-peak profits if a trailing stop is already active.
    # This prioritizes "let winners run" once trailing is engaged.
    # ===============================
    if (rsi is not None and rsi > RSI_PEAK_THRESHOLD and 
        profit_after_fees >= min_rsi_profit and 
        coin_balance > 0 and 
        not asset.get("trailing_active", False)):  # <-- ADDED THIS CONDITION
        
        ts = get_timestamp()
        dev_mark("SELL", f"{symbol} RSI peak sell — RSI {rsi}, profit(after fees) {profit_after_fees:.2f}% (target {min_rsi_profit:.1f}%)")
        log_to_file(f"[{ts}] 🔵 {symbol} RSI PEAK SELL: RSI={rsi} at {format_price(price)} (+{profit_after_fees:.2f}% after fees)")
        return perform_sell(symbol, asset, price, wallet, "rsi_peak", live_prices, rsi)

    # ===============================
    # 🛑 MAX DCA PROFIT EXIT - DYNAMIC TARGET
    # ===============================
    if (asset["dca_count"] == MAX_DCA_BUYS and 
        profit_after_fees >= min_dca_profit):
        
        ts = get_timestamp()
        dev_mark("SELL", f"{symbol} DCA max exit — price {format_price(price)}, profit(after fees) {profit_after_fees:.2f}% (target {min_dca_profit:.1f}%)")
        log_to_file(f"[{ts}] 🟡 {symbol} DCA MAX SELL: Sold after 5 DCA buys at {format_price(price)} (+{profit_after_fees:.2f}% after fees)")
        return perform_sell(symbol, asset, price, wallet, "dca_exit", live_prices, rsi)

    # ===============================
    # 🛑 STOP-LOSS CONDITION - UNCHANGED
    # ===============================
    stop_loss_triggered = (asset.get("stop_loss_price") is not None and
                          price <= asset["stop_loss_price"] and
                          not asset["trailing_active"])
    
    if stop_loss_triggered:
        ts = get_timestamp()
        dev_mark("STOP", f"{symbol} stop-loss — price {format_price(price)} ≤ stop {format_price(asset['stop_loss_price'])}")
        return perform_sell(symbol, asset, price, wallet, "stop_loss", live_prices, rsi)
    
    # ===============================
    # 📊 UPDATE TRACKING DATA
    # ===============================
    update_highest_price_since_buy(asset, price, symbol, wallet)
    patch_trailing_high_if_needed(asset, price, symbol, wallet)
    
    # ===============================
    # 🟢 TRAILING STOP ACTIVATION - DYNAMIC TARGET
    # ===============================
    # Activate trailing stop at lower profit in volatile markets
    min_trailing_activation = 3.0 if volatility > 0.08 else 4.0
    if (not asset["trailing_active"] and 
        profit_after_fees >= min_trailing_activation):
        activate_trailing_stop(asset, price, avg_buy_price, symbol, wallet)
    
    # ===============================
    # 🟠 TRAILING STOP SELL - FEE AWARE
    # ===============================
    if asset["trailing_active"]:
        update_trailing_high(asset, price, symbol, wallet)
        
        # Check if price dropped 1% from trailing high AND we still have profit after fees
        trailing_sell_trigger = price <= asset["trailing_high"] * 0.99
        still_profitable = profit_after_fees >= MIN_PROFIT_THRESHOLD * 100
        
        if trailing_sell_trigger and still_profitable:
            dev_mark("TRAIL", f"{symbol} trailing stop SELL — profit(after fees) {profit_after_fees:.2f}%")
            return perform_sell(symbol, asset, price, wallet, "trailing", live_prices, rsi)
        elif trailing_sell_trigger and not still_profitable:
            # Trailing stop triggered but we'd lose money - just log it, don't sell
            dev_mark("BLOCK", f"{symbol} trailing stop suppressed — profit(after fees) {profit_after_fees:.2f}%")
    
    # If we get here, no sell conditions were met
    return False

# ===========================================================================================
# PORTFOLIO DISPLAY - Show current status of all holdings
# ===========================================================================================

def print_portfolio_status(wallet, live_prices, price_lines):
    """
    Displays a comprehensive overview of our trading portfolio.
    
    Shows:
    1) Individual coin status lines in TWO COLUMNS × 8 ROWS
    2) Separator line between status and values
    3) Coin values in TWO LINES of 8 coins each with PERFECT ALIGNMENT
    4) Cash, coin value, and total portfolio value on one line
    5) Net profit/loss since launch
    
    This gives a quick visual summary of how our trading is performing.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] === Portfolio Status ===")
    
    # Print individual coin status lines as two columns × 8 rows
    # (If you have >16 coins, only the first 16 will show here; extend as needed.)
    print_in_two_columns(price_lines, rows=8, col_width=42)
    
    # Add separator line between status display and coin values
    print("-" * 85)
    
    # CALCULATE PORTFOLIO VALUES
    cash = wallet["cash_balance"]
    total_coin_value = 0   # Track total value of all coin holdings
    
    # Calculate value of each coin holding and format for perfect alignment
    # Fixed width formatting: each entry is exactly 15 characters regardless of symbol length
    coin_value_parts = []
    symbols_list = list(TRADING_PAIRS.keys())  # Get ordered list of symbols
    
    for symbol in symbols_list:
        coin_balance = wallet["assets"][symbol]["coin_balance"]
        price = live_prices.get(symbol, 0.0)
        value = coin_balance * price  # Total value of this coin holding
        total_coin_value += value
        
        # ALWAYS show full dollar amount with 2 decimal places, NO truncation or abbreviations
        value_str = f"${value:.2f}"
        
        # Calculate dynamic spacing to make EXACTLY 15 characters total
        # Format: "SYMBOL: $value.00 " where total length = 15
        symbol_colon = f"{symbol}: "  # Symbol + ": "
        remaining_space = 15 - len(symbol_colon) - 1  # -1 for trailing space
        
        # Create exactly 15-character entry regardless of symbol length
        formatted_entry = f"{symbol_colon}{value_str:>{remaining_space}} "
        coin_value_parts.append(formatted_entry)

    # DISPLAY COIN VALUES: exactly two lines, 8 coins each with PERFECT VERTICAL ALIGNMENT
    # Ensure top coins align perfectly with bottom coins
    coins_per_line = 8
    
    # Split into two groups of 8
    top_line_coins = coin_value_parts[:coins_per_line]      # BTC, ETH, LTC, SOL, CRO, DOGE, XRP, LINK
    bottom_line_coins = coin_value_parts[coins_per_line:coins_per_line*2]  # ADA, AVAX, DOT, ATOM, ARB, OP, SUI, TON
    
    # Ensure both lines have exactly 8 entries (pad with empty if needed)
    while len(top_line_coins) < coins_per_line:
        top_line_coins.append(" " * 15)  # 15 spaces to match format
    while len(bottom_line_coins) < coins_per_line:
        bottom_line_coins.append(" " * 15)
    
    # Print both lines with perfect alignment (each entry is exactly 15 chars, no space after "|")
    top_line = "|".join(top_line_coins)
    bottom_line = "|".join(bottom_line_coins)
    
    print(top_line)
    print(bottom_line)

    # DISPLAY PORTFOLIO TOTALS (cash, coins, and total on one line)
    total = cash + total_coin_value
    print(f"Cash:${cash:.2f} |Coins:${total_coin_value:.2f} |Total:${total:.2f}")
    
    # CALCULATE AND DISPLAY PROFIT/LOSS
    net_change = total - LAUNCH_BALANCE  # Profit/loss since starting
    net_pct = (net_change / LAUNCH_BALANCE * 100) if LAUNCH_BALANCE > 0 else 0.0
    print(f"🔍 Net P/L since launch: ${net_change:.2f} ({net_pct:+.2f}%)")
    print("-" * 60 + "\n")  # Separator line

# ===========================================================================================
# STOP-LOSS AND TRAILING STOP MANAGEMENT
# ===========================================================================================

def update_highest_price_since_buy(asset, price, symbol, wallet):
    """
    Tracks the highest price seen since we bought a coin.
    
    This is used for:
    1. Determining when to activate trailing stops
    2. Calculating trailing stop levels
    3. Monitoring unrealized gains
    
    Only updates if current price is higher than recorded high.
    """
    old_high = asset.get("highest_price_since_buy", 0.0)
    if price > old_high:  # New high reached
        asset["highest_price_since_buy"] = price
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dev_mark("INFO", f"{symbol} new post-buy high: {old_high:.2f} -> {price:.2f}", to_console=False)
        save_wallet(wallet)  # Persist the change

def patch_trailing_high_if_needed(asset, price, symbol, wallet):
    """
    Fixes missing trailing_high data if trailing stop is active.
    
    Sometimes trailing stops can be activated but missing the high price.
    This function detects and fixes that inconsistency.
    """
    if asset["trailing_active"] and asset["trailing_high"] == 0.0:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dev_mark("ALERT", f"{symbol} patched trailing_high 0.0 -> {price:.2f} (trailing_active=True)")
        asset["trailing_high"] = price
        save_wallet(wallet)

def activate_trailing_stop(asset, price, avg_buy_price, symbol, wallet):
    """
    Activates trailing stop-loss when coin becomes profitable.
    
    Trailing stops lock in profits by following the price up.
    They trigger a sell if price drops from the highest point.
    
    Activated when price is 3% above our average buy price.
    """
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    dev_mark("TRAIL", f"{symbol} trailing stop ACTIVATED — high {asset['trailing_high']:.2f} -> {price:.2f}")
    
    asset["trailing_active"] = True  # Enable trailing stop
    asset["trailing_high"] = price  # Set initial trailing high
    
    # Log this important event
    log_to_file(f"[{ts}] 🟢 {symbol} Trailing stop-loss ACTIVATED at ${price:.2f} (avg buy: ${avg_buy_price:.2f})")
    save_wallet(wallet)

def update_trailing_high(asset, price, symbol, wallet):
    """
    Updates the trailing high price if current price is higher.
    
    The trailing high tracks the highest price since trailing stop activation.
    If price drops significantly from this high, trailing stop triggers a sell.
    """
    old_trail = asset["trailing_high"]
    if price > old_trail:  # New trailing high reached
        asset["trailing_high"] = price
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dev_log(f"{symbol} trailing_high updated at {ts}: {old_trail:.2f} -> {price:.2f}")
        save_wallet(wallet)

def update_stop_loss_price(asset, wallet, symbol=None, current_price=None):
    """
    Updates the stop-loss price based on current average buy price.
    
    Stop-loss prevents large losses by selling if price drops too much.
    Set at 5% below our average buy price (STOP_LOSS_PCT = 0.05).
    
    Only active when we own coins and have an average buy price.
    
    NEW: Uses current live price for precision calculation when available.
    """
    if asset["average_buy_price"] > 0:  # We own coins
        # Calculate stop-loss price (5% below average buy price)
        # Precision: use current live price if available; fallback to avg buy price.
        ref_price_for_precision = current_price if current_price is not None else asset["average_buy_price"]
        precision = 5 if ref_price_for_precision < 10 else 2
        new_stop = round(asset["average_buy_price"] * (1 - STOP_LOSS_PCT), precision)
        
        # Only update if price changed (avoid unnecessary saves)
        if asset.get("stop_loss_price") != new_stop:
            asset["stop_loss_price"] = new_stop
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if symbol:
                dev_mark("STOP", f"{symbol} stop-loss updated: {asset['stop_loss_price']}")
            else:
                dev_log(f"Stop-loss updated at {ts}: {asset['stop_loss_price']}")
            save_wallet(wallet)
    else:
        # We don't own coins, clear stop-loss
        if asset.get("stop_loss_price") is not None:
            asset["stop_loss_price"] = None
            save_wallet(wallet)

# ===========================================================================================
# TECHNICAL ANALYSIS - RSI and Market Sentiment Calculations
# ===========================================================================================

def calculate_rsi(prices, period=14):
    """
    Calculates RSI (Relative Strength Index) - a key trading indicator.
    
    RSI measures price momentum on a scale of 0-100:
    🟢 RSI < 30 = OVERSOLD (Good time to buy - price likely to bounce up)
    🟡 RSI 30-70 = NEUTRAL (Normal trading range)
    🔴 RSI > 70 = OVERBOUGHT (Avoid buying - price likely to fall)
    
    Our bot only buys when RSI < 30 to ensure we're buying at good prices.
    
    HOW RSI IS CALCULATED:
    1. Calculate price changes between periods
    2. Separate gains from losses
    3. Calculate average gains and losses over 14 periods
    4. Calculate Relative Strength (RS) = Average Gain / Average Loss
    5. RSI = 100 - (100 / (1 + RS))
    
    Parameters:
    - prices: List of recent price values (need at least 15 for 14-period RSI)
    - period: Number of periods for calculation (standard is 14)
    
    Returns:
    - Float: RSI value 0-100, or None if insufficient data
    """
    # Check if we have enough price data (need period + 1 for delta calculations)
    if len(prices) < period + 1:
        return None  # Not enough data yet - need more price history

    # STEP 1: Calculate price changes (deltas) between consecutive prices
    # Example: prices [100, 102, 98] → deltas [+2, -4]
    deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    
    # STEP 2: Separate gains and losses
    gains = [d for d in deltas if d > 0]   # Only positive price changes
    losses = [-d for d in deltas if d < 0] # Convert negative changes to positive
    
    # STEP 3: Calculate average gains and losses over the period
    # Use only the most recent 'period' number of gains/losses
    # Add tiny number to avoid division by zero
    avg_gain = sum(gains[-period:]) / period if gains else 0.00001
    avg_loss = sum(losses[-period:]) / period if losses else 0.00001

    # STEP 4: Calculate Relative Strength and RSI
    try:
        rs = avg_gain / avg_loss  # Relative Strength
    except ZeroDivisionError:
        rs = 100  # Assign high value if no losses (all gains)
    
    # Apply RSI formula
    rsi = 100 - (100 / (1 + rs))
    
    return round(rsi, 2)  # Round to 2 decimal places for clean display

def get_market_sentiment():
    """
    Analyzes overall market sentiment by counting oversold coins.
    
    Market sentiment affects how aggressively we trade:
    - PANIC_BUY: 4+ coins oversold → Increase buy sizes by 50%
    - BEARISH: 2-3 coins oversold → Normal DCA strategy
    - NEUTRAL: 0-1 coins oversold → Be more selective
    
    This helps us buy more during market crashes (when opportunities are best)
    and be more cautious during normal or bullish conditions.
    """
    oversold_count = 0
    
    # Count how many coins have RSI < 30 (oversold)
    for symbol in TRADING_PAIRS:
        prices = recent_prices.get(symbol)
        if not prices:  # Skip if no price history yet
            continue
        
        rsi = calculate_rsi(prices)
        if rsi is not None and rsi < 30:  # Coin is oversold
            oversold_count += 1
            
    # Determine market sentiment based on oversold count
    if oversold_count >= 4:      # Market panic - many coins oversold
        return "PANIC_BUY"       # Be very aggressive
    elif oversold_count >= 2:    # Market stress - some coins oversold
        return "BEARISH"         # Use normal strategy
    else:                        # Market stable - few/no coins oversold
        return "NEUTRAL"         # Be more selective

def get_rsi_threshold(symbol):
    """
    Calculates adaptive RSI threshold based on market volatility.
    
    In high volatility markets, we use looser thresholds (buy earlier).
    In low volatility markets, we use stricter thresholds (wait for better deals).
    
    Volatility is measured as coefficient of variation over last 10 prices.
    """
    prices = recent_prices[symbol]
    if len(prices) < 10:
        return 30  # Default threshold if insufficient data
    
    # Calculate volatility of recent prices
    import numpy as np
    recent_prices_subset = prices[-10:]  # Last 10 prices
    volatility = np.std(recent_prices_subset) / np.mean(recent_prices_subset)
    
    # Adjust threshold based on volatility
    if volatility > 0.1:        # High volatility (>10%)
        return 35               # Less strict - buy at RSI 35
    elif volatility > 0.05:     # Medium volatility (5-10%)
        return 30               # Standard threshold
    else:                       # Low volatility (<5%)
        return 25               # More strict - wait for RSI 25

def calculate_smart_reentry_threshold(price, rsi):
    """
    Calculates intelligent re-entry price after selling a coin.
    
    The re-entry threshold determines when we'll consider buying again.
    It's based on current market conditions:
    
    - High RSI (>70): Set conservative threshold (only 1% below sell price)
    - Low RSI (<40): Set aggressive threshold (3% below sell price)
    - Normal RSI: Set neutral threshold (2% below sell price)
    
    This prevents buying back immediately at high prices while enabling
    quick re-entry during market dips.
    """
    if rsi is not None:
        if rsi > 70:             # Overbought market
            return price * 0.99  # Conservative re-entry (1% below)
        elif rsi < 40:           # Oversold market
            return price * 0.97  # Aggressive re-entry (3% below)
    
    return price * 0.98  # Neutral fallback (2% below)

def calculate_current_volatility(symbol):
    """
    Calculates current volatility for dynamic profit targeting.
    
    Returns coefficient of variation (std dev / mean) for recent prices.
    Higher values indicate more volatile markets.
    """
    prices = recent_prices.get(symbol, [])
    if len(prices) < 10:
        return 0.05  # Default moderate volatility
    
    import numpy as np
    recent_subset = prices[-10:]  # Last 10 prices
    return np.std(recent_subset) / np.mean(recent_subset)

def calculate_ema(prices, period=5):
    """
    Calculates the Exponential Moving Average (EMA) over a given period.
    
    EMA gives more weight to recent prices, making it more responsive than SMA.
    Used for trend confirmation - price above EMA indicates upward momentum.
    
    Parameters:
    - prices: List of recent price values
    - period: Number of periods for EMA calculation (default 5)
    
    Returns:
    - Float: EMA value, or None if insufficient data
    """
    if len(prices) < period:
        return None  # Not enough data for EMA calculation
    
    # Start with simple average of first 'period' prices
    ema = sum(prices[-period:]) / period
    
    # Calculate smoothing factor (alpha)
    multiplier = 2 / (period + 1)
    
    # Apply EMA formula to remaining prices
    for price in prices[-period+1:]:
        ema = (price - ema) * multiplier + ema
    
    return round(ema, 6)  # Round to 6 decimal places for precision

# ===========================================================================================
# TRADING DECISION LOGIC - Organized decision-making system
# ===========================================================================================

class TradingDecision:
    """
    Encapsulates all trading decision logic in one organized class.
    
    This class takes current market data and determines what trading
    action (if any) should be taken for a specific coin.
    
    It handles:
    - Force buy/sell commands from config file
    - RSI-based buy signals
    - DCA progression logic
    - Buy urgency calculations
    
    Using a class keeps the decision logic organized and testable.
    """
    
    def __init__(self, symbol, asset, price, rsi, cash_balance, wallet, live_prices):
        """Initialize with current market and wallet state."""
        self.symbol = symbol           # Coin symbol (BTC, ETH, etc.)
        self.asset = asset            # Asset data from wallet
        self.price = price            # Current market price
        self.rsi = rsi               # Current RSI value
        self.cash_balance = cash_balance  # Available cash
        self.wallet = wallet          # NEW
        self.live_prices = live_prices  # NEW
        self.prev_rsi = None            # Previous loop's RSI (set by caller later)

    def should_force_sell(self, force_sell):
        """
        Check if manual force sell command is active.
        
        Force sells override all other logic - they execute immediately
        if we own any coins of this type.
        """
        return (force_sell.get(self.symbol, False) and 
                self.asset["coin_balance"] > 0)
    
    def should_force_buy(self, force_buy):
        """
        Check if manual force buy command should trigger.
        
        Force buys execute when:
        1. Force buy threshold is set in config
        2. Current price is at or below the threshold
        3. We have cash available
        4. No buy restrictions are active
        """
        return (force_buy.get(self.symbol, None) is not None and
                self.price <= force_buy[self.symbol] and
                self.cash_balance > 0 and
                not self.asset.get("skip_buy_this_loop", False))
    
    def rsi_crossed_up(self, prev_rsi, current_rsi, threshold):
        """
        Check if RSI crossed up through threshold (oversold to normal/overbought).
        
        Returns True if:
        - Previous RSI was below threshold (oversold)
        - Current RSI is at or above threshold (crossed up)
        """
        if prev_rsi is None or current_rsi is None:
            return False
        return prev_rsi < threshold and current_rsi >= threshold
    
    def get_buy_urgency(self):
        """
        Determine buy urgency based on RSI oversold levels.
        
        Returns:
        - "HIGH": Very oversold (RSI < 25) - bypass normal thresholds
        - "NORMAL": Moderately oversold - follow normal DCA rules  
        - "LOW": Not oversold - be very selective
        """
        if self.rsi is not None and self.rsi < 25:
            return "HIGH"    # Very oversold - urgent buy signal
        elif self.rsi is not None and self.rsi < get_rsi_threshold(self.symbol):
            return "NORMAL"  # Moderately oversold - normal buy signal
        else:
            return "LOW"     # Not oversold - avoid buying
    
    def should_dca_buy(self, config_flags=None):
        """
        Determines if we should execute a DCA (Dollar Cost Averaging) buy.
        
        NEW RSI CROSSOVER STRATEGY:
        Only buys when RSI crosses UP from oversold to normal levels, indicating
        potential price reversal from oversold conditions.
        
        DCA buy conditions:
        1. RSI data available and crossed up through adaptive threshold
        2. Price below buy threshold (BYPASSED for RSI crossover entries)
        3. Recent price reversal confirmed (price trending up from recent low)
        4. EMA-5 confirmation (optional - price above EMA-5 if enabled)
        5. Buy cooldown period has passed (15 minutes)
        6. Have cash available
        7. Haven't reached maximum DCA buys for this coin
        8. No buy restrictions active this loop
        
        ENHANCED: Now uses RSI crossover strategy instead of continuous oversold buying
        """
        dca_count = self.asset["dca_count"]
        config_flags = config_flags or {}
        
        # ===============================
        # RSI CROSSOVER CHECK - REQUIRED
        # ===============================
        # Must have current RSI data
        if self.rsi is None:
            return False
        
        # Check if RSI crossed up through adaptive threshold
        adaptive_threshold = get_rsi_threshold(self.symbol)
        # Use the previous RSI captured before this loop's calculation
        prev_rsi = self.prev_rsi
        
        if not self.rsi_crossed_up(prev_rsi, self.rsi, adaptive_threshold):
            return False  # No RSI crossover, no buy
        
        dev_log(f"{self.symbol} RSI CROSSOVER detected: {prev_rsi} -> {self.rsi} (threshold: {adaptive_threshold})")
        
        # ===============================
        # BUY COOLDOWN CHECK
        # ===============================
        current_time = int(time.time())
        last_buy_time = self.asset.get("last_buy_ts", 0)
        time_since_last_buy = current_time - last_buy_time
        
        if time_since_last_buy < MIN_BUY_COOLDOWN_SECS:
            cooldown_remaining = MIN_BUY_COOLDOWN_SECS - time_since_last_buy
            dev_log(f"{self.symbol} BUY BLOCKED: Cooldown active, {cooldown_remaining}s remaining")
            return False
        
        # ===============================
        # PRICE THRESHOLD CHECK (bypassed for RSI-crossover entries)
        # ===============================
        # Intentionally skipped: RSI crossover is the primary trigger.
        # Optional safety rail (disabled):
        # bt = self.asset.get("buy_threshold")
        # if bt and self.price > bt * 1.02:  # 2% above your last threshold
        #     dev_log(f"{self.symbol} BUY BLOCKED: price {self.price:.6f} > guardrail {bt*1.02:.6f}")
        #     return False
        # ===============================
        # PRICE REVERSAL CONFIRMATION
        # ===============================
        # Check for short-term price reversal to avoid buying during continued falls
        recent_price_data = recent_prices.get(self.symbol, [])
        recent_trend_confirmed = True  # Default to true if insufficient data
        
        if len(recent_price_data) >= 4:  # Need at least 4 price points for trend analysis
            # Check if current price is higher than recent prices (showing reversal)
            price_2min_ago = recent_price_data[-3]  # 2-3 minutes ago
            price_3min_ago = recent_price_data[-4]  # 3-4 minutes ago
            
            # Confirm reversal: current price should be higher than recent prices
            current_vs_2min = self.price > price_2min_ago
            current_vs_3min = self.price > price_3min_ago
            
            # Additional check: ensure we're not in a steep downtrend
            recent_decline = (price_2min_ago - price_3min_ago) / price_3min_ago if price_3min_ago > 0 else 0
            not_steep_decline = recent_decline > -0.01  # Not declining more than 1% per minute
            
            # Anti-pump protection: ensure price increase isn't too rapid (>1% per minute)
            recent_increase = (self.price - price_2min_ago) / price_2min_ago if price_2min_ago > 0 else 0
            not_rapid_pump = recent_increase < 0.01  # Not increasing more than 1% per minute
            
            # Trend is confirmed if price is recovering AND not in steep decline AND not pumping
            recent_trend_confirmed = (current_vs_2min or current_vs_3min) and not_steep_decline and not_rapid_pump
            
            # Log trend analysis for debugging
            if not recent_trend_confirmed:
                decline_pct = recent_decline * 100
                increase_pct = recent_increase * 100
                dev_log(f"{self.symbol} BUY BLOCKED: Price trend not confirmed - current: {self.price:.6f}, 2min ago: {price_2min_ago:.6f}, 3min ago: {price_3min_ago:.6f}, decline: {decline_pct:.2f}%, increase: {increase_pct:.2f}%")
                return False
            else:
                dev_log(f"{self.symbol} Price reversal CONFIRMED - current: {self.price:.6f} > recent prices, proceeding with DCA analysis")
        
        # ===============================
        # EMA-5 FILTER (OPTIONAL)
        # ===============================
        # Additional trend confirmation using EMA-5
        use_ema_filter = config_flags.get("USE_EMA_FILTER", False)
        ema_confirmed = True  # Default to true if EMA filter is disabled
        
        if use_ema_filter and len(recent_price_data) >= 5:
            ema5 = calculate_ema(recent_price_data, period=5)
            if ema5 is not None:
                ema_confirmed = self.price > ema5
                if ema_confirmed:
                    dev_log(f"{self.symbol} EMA-5 CONFIRMED: Price {self.price:.6f} > EMA-5 {ema5:.6f}")
                else:
                    dev_log(f"{self.symbol} BUY BLOCKED: Price {self.price:.6f} BELOW EMA-5 {ema5:.6f} - waiting for trend confirmation")
                    return False
            else:
                dev_log(f"{self.symbol} EMA-5 calculation failed - proceeding without EMA filter")
        elif use_ema_filter:
            dev_log(f"{self.symbol} Insufficient data for EMA-5 ({len(recent_price_data)} prices) - proceeding without EMA filter")
        
        # ===============================
        # FINAL CHECKS
        # ===============================
        # ----- 5th DCA cash guard ---------------------------------------------
        # If the *next* buy would be the 5th (i.e., at MAX_DCA_BUYS), require a minimum cash ratio.
        if self.asset["dca_count"] + 1 == MAX_DCA_BUYS:
            total, _ = get_portfolio_totals(self.wallet, self.live_prices)
            cash_ratio = (self.wallet["cash_balance"] / total) if total > 0 else 0.0
            if cash_ratio < FIFTH_DCA_MIN_CASH_RATIO:
                dev_log(
                    f"{self.symbol} 5th DCA BLOCKED: cash ratio {cash_ratio:.1%} "
                    f"< required {FIFTH_DCA_MIN_CASH_RATIO:.0%}"
                )
                return False
        # ----------------------------------------------------------------------
        
        # All conditions must be true for DCA buy
        return (self.cash_balance > 0 and
                dca_count < MAX_DCA_BUYS and
                not self.asset.get("skip_buy_this_loop", False))
            

def process_asset_trading(symbol, pair_info, wallet, live_prices, force_buy, force_sell, config_flags=None):
    """
    Processes all trading logic for a single cryptocurrency with RSI calculated every loop.
    
    This is the main function that:
    1. Fetches current price from exchange
    2. Updates price history and calculates RSI every loop (when sufficient data)
    3. Checks for trading opportunities using RSI crossover strategy
    4. Executes trades if conditions are met
    5. Updates stop-losses and trailing stops
    
    ENHANCED: Now calculates RSI every loop for responsive crossover detection
    
    Called once per coin in each trading loop iteration.
    
    Returns:
    - (True, RSI): If a trade occurred
    - (False, RSI): If no trade occurred
    """
    global last_rsi_values
    asset = wallet["assets"][symbol]  # Get this coin's data from wallet
    config_flags = config_flags or {}  # Default to empty dict if None
    
    # Skip disabled pairs (circuit open)
    if _pair_is_disabled(symbol):
        dev_log(f"{symbol} skipped — pair circuit open")
        return False, None
    
    # STEP 1: Get current market price
    price = fetch_live_price(symbol, pair_info)
    live_prices[symbol] = price  # Store for portfolio calculations
    time.sleep(API_CALL_DELAY)   # Rate limiting delay
    
    # Skip if we couldn't get a valid price
    if price <= 0:
        dev_log(f"Skipping {symbol} - invalid price: {price}")
        return False, None  # No trade occurred, no RSI available

    # STEP 2: Capture previous RSI, then update history and calculate new RSI
    prev_rsi = last_rsi_values.get(symbol)
    recent_prices[symbol].append(price)  # Always add latest price to history
    
    # Keep price history manageable (last 50 prices)
    if len(recent_prices[symbol]) > 50:
        recent_prices[symbol] = recent_prices[symbol][-50:]
    
    # Calculate RSI every loop when we have enough data
    rsi = None
    if len(recent_prices[symbol]) >= 15:
        rsi = calculate_rsi(recent_prices[symbol])
        if rsi is not None:
            # Update last RSI values for crossover detection
            last_rsi_values[symbol] = rsi
            dev_log(f"{symbol} RSI calculated: {rsi}")
        else:
            dev_log(f"{symbol} RSI calculation failed despite sufficient data")
    else:
        dev_log(f"{symbol} RSI calculation skipped: only {len(recent_prices[symbol])} prices (need 15)")
    
    # STEP 3: Initialize/update asset tracking data
    initialize_asset_state(asset, price, wallet, symbol)
    
    # STEP 4: Create trading decision helper
    cash_balance = wallet["cash_balance"]
    decision = TradingDecision(symbol, asset, price, rsi, cash_balance, wallet, live_prices)
    decision.prev_rsi = prev_rsi  # attach the previous RSI from before this loop
    
    # STEP 5: Check trading conditions in priority order
    
    # Highest priority: Force sell commands
    if decision.should_force_sell(force_sell):
        return handle_force_sell(symbol, asset, price, wallet, live_prices, rsi)
    
    # Second priority: Force buy commands
    if decision.should_force_buy(force_buy):
        return handle_force_buy(symbol, asset, price, wallet, live_prices, rsi, force_buy)
    
    # Third priority: RSI crossover DCA buys (now with EMA filter support)
    if decision.should_dca_buy(config_flags):
        return handle_dca_buy(symbol, asset, price, wallet, live_prices, rsi, decision)
    
    # Fourth priority: Check sell conditions (now fee-aware!)
    if check_sell_conditions(symbol, asset, price, wallet, live_prices, rsi):
        return True, rsi  # Sell occurred
    
    # No trading action taken
    return False, rsi

def handle_dca_buy(symbol, asset, price, wallet, live_prices, rsi, decision):
    """
    Handles execution of DCA (Dollar Cost Averaging) buy orders using RSI crossover strategy.
    
    DCA buys are made when RSI crosses up from oversold levels, indicating
    potential price reversal and recovery opportunity.
    
    This strategy minimizes risk by only buying on confirmed oversold reversals
    rather than during continuous decline.
    """
    prev_rsi = decision.prev_rsi
    adaptive_threshold = get_rsi_threshold(symbol)
    
    dev_log(f"{symbol} RSI CROSSOVER BUY triggered: RSI {prev_rsi} -> {rsi} (threshold: {adaptive_threshold}), price={format_price(price)}, threshold={format_price(asset['buy_threshold']) if asset['buy_threshold'] else 'None'}")
    asset["skip_buy_this_loop"] = True
    
    if perform_buy(symbol, asset, price, wallet, live_prices, rsi):
        asset["buy_threshold"] = adaptive_threshold  # Update to new threshold
        asset["buy_threshold_source"] = "auto"
        update_stop_loss_price(asset, wallet, symbol, price)
        save_wallet(wallet)
        return True, rsi  # Trade occurred
    
    return False, rsi

def initialize_asset_state(asset, price, wallet, symbol):
    """
    Initializes and updates asset tracking state.
    
    This function ensures:
    1. Stop-loss prices are up to date
    2. Loop restriction flags are reset
    3. Buy thresholds are set if missing with SMART PRICING
    4. Asset data is consistent and saved
    """
    # Ensure stop-loss field exists
    if "stop_loss_price" not in asset:
        asset["stop_loss_price"] = None
    
    # Update stop-loss based on current average buy price (with current price for precision)
    update_stop_loss_price(asset, wallet, symbol, price)
    
    # Reset loop restriction flags (these prevent rapid trading)
    if asset.get("skip_sell_this_loop"):
        asset["skip_sell_this_loop"] = False
    if asset.get("skip_buy_this_loop"):
        asset["skip_buy_this_loop"] = False
        save_wallet(wallet)  # Save flag reset
    
    # SMART BUY THRESHOLD: Auto-set with market-aware pricing
    if asset["buy_threshold"] is None and price > 0:
        # Calculate smart threshold based on recent volatility and RSI
        smart_threshold_pct = calculate_smart_threshold_percentage(symbol, price)
        threshold = round(price * (1 - smart_threshold_pct), 5 if price < 10 else 2)
        asset["buy_threshold"] = threshold
        asset["buy_threshold_source"] = "auto"
        save_wallet(wallet)
        
        # Log the automatic threshold setting
        threshold_display = format_price(threshold)
        price_display = format_price(price)
        dev_log(f"{symbol} auto-set SMART buy_threshold to {threshold_display} ({smart_threshold_pct*100:.1f}% below current price {price_display})")

def calculate_smart_threshold_percentage(symbol, current_price):
    """
    Calculates intelligent buy threshold percentage based on market conditions.
    
    More volatile coins get larger thresholds (catch bigger dips).
    Less volatile coins get smaller thresholds (wait for better deals).
    
    Returns percentage to subtract from current price (0.01 = 1% below)
    """
    prices = recent_prices.get(symbol, [])
    
    # Default to 1% if insufficient data
    if len(prices) < 10:
        return 0.01
    
    # Calculate recent volatility (last 10 prices)
    recent_subset = prices[-10:]
    import numpy as np
    volatility = np.std(recent_subset) / np.mean(recent_subset)
    
    # Base threshold depending on volatility
    if volatility > 0.08:      # High volatility (>8%)
        base_threshold = 0.025  # 2.5% threshold - catch bigger dips
    elif volatility > 0.04:    # Medium volatility (4-8%)
        base_threshold = 0.015  # 1.5% threshold - balanced
    else:                      # Low volatility (<4%)
        base_threshold = 0.008  # 0.8% threshold - catch small dips
    
    # Adjust for recent price trend
    if len(prices) >= 5:
        recent_trend = (prices[-1] - prices[-5]) / prices[-5]
        if recent_trend < -0.02:  # Falling trend (>2% down)
            base_threshold = min(base_threshold * 1.3, 0.035)  # Increase threshold up to 3.5%
    
    return max(0.005, min(0.035, base_threshold))  # Clamp between 0.5% and 3.5%

# ===========================================================================================
# MAIN TRADING LOOP - The heart of the bot that runs continuously
# ===========================================================================================

def main():
    """
    Main trading loop - this is where the magic happens!
    
    This function runs continuously and:
    1. Checks each cryptocurrency for trading opportunities
    2. Executes buy/sell orders based on market conditions
    3. Updates portfolio status and saves data
    4. Sleeps for a bit, then repeats the cycle
    
    The loop continues until you stop it with Ctrl+C
    """
    print("🤖 Trading bot started. Press Ctrl+C to stop.")
    print("📊 The bot will now monitor prices and execute trades automatically.")
    print("📝 Check trade_log.txt for trading activity and dev_log.txt for technical details.")
    print("-" * 80)
    
    # Initialize dictionary to store current prices for all coins
    live_prices = {symbol: 0.0 for symbol in TRADING_PAIRS}
    
    # Store last calculated RSI values for display purposes
    last_rsi_values_display = {symbol: None for symbol in TRADING_PAIRS}
    
    loop_count = 0  # Track how many loops we've completed
    
    # Main infinite loop - keeps running until you stop it
    while True:
        try:
            loop_count += 1  # Increment loop counter
            
            # Read force commands from config file each loop (allows manual intervention)
            force_buy, force_sell, config_flags = read_thresholds()
            
            # Light system check each loop; don't stop trading, just log
            if not kraken_system_ok():
                dev_log("System status not fully online; continuing cautiously")
            
            price_lines = []           # Will store status lines for each coin
            trades_made_this_loop = False  # Track if any trades happened
            
            # PROCESS EACH CRYPTOCURRENCY
            # Go through each coin and check if we should buy or sell
            for symbol, pair_info in TRADING_PAIRS.items():
                # Skip coins that are marked as inactive
                if not pair_info.get("TRADING_ACTIVE", True):
                    dev_log(f"Skipping {symbol} as it is marked inactive.")
                    continue
                
                # Process trading logic for this specific coin (with EMA filter support)
                trade_occurred, rsi = process_asset_trading(
                    symbol, pair_info, wallet, live_prices, force_buy, force_sell, config_flags
                )
                
                # Update last known RSI value if we got a new one
                if rsi is not None:
                    last_rsi_values_display[symbol] = rsi
                
                # If a trade happened, note it
                if trade_occurred:
                    trades_made_this_loop = True
                
                # BUILD STATUS LINE for portfolio display
                asset = wallet["assets"][symbol]
                price = live_prices.get(symbol, 0.0)
                price_display = format_price(price)
                
                # Calculate profit/loss percentage for this coin
                avg_buy_price = asset.get('average_buy_price', 0.0)
                if avg_buy_price > 0 and asset['coin_balance'] > 0:
                    # Calculate percentage gain/loss
                    pl_pct = ((price - avg_buy_price) / avg_buy_price * 100)
                    pl_display = f"({format_percentage(pl_pct)})"
                else:
                    pl_display = ""  # No P/L if we don't own any
                
                # Show if trailing stop is active
                trailing_status = " T" if asset.get('trailing_active', False) else "  "
                
                # Display RSI value - fresh every loop, no asterisk needed
                display_rsi = rsi if rsi is not None else last_rsi_values_display[symbol]
                if display_rsi is not None:
                    rsi_display = f"RSI:{display_rsi:>5.1f}"
                else:
                    rsi_display = "RSI:N/A"
                
                # Add EMA filter status indicator if enabled
                ema_status = " E" if config_flags.get("USE_EMA_FILTER", False) else ""
                
                # Narrower status line so two columns fit nicely (matches col_width=42)
                status_line = (
                    f"{symbol:<5} {price_display:<10} {pl_display:<9} "
                    f"DCA:{asset['dca_count']}/{MAX_DCA_BUYS}{trailing_status}{ema_status} "
                    f"{rsi_display}"
                )
                price_lines.append(status_line)
            
            # DISPLAY PORTFOLIO STATUS
            # Show current state of all our holdings
            print_portfolio_status(wallet, live_prices, price_lines)
            
            # PERIODIC MAINTENANCE
            # Every 5 loops, do some housekeeping quietly in the background
            if loop_count % 5 == 0:
                save_price_history(recent_prices)  # Save price data to file
                cleanup_price_cache()              # Clean up old cached prices
            
            # SLEEP BETWEEN LOOPS - OPTIMIZED
            # Wait 60 seconds (1 minute) instead of 15 seconds
            # This aligns better with our RSI crossover strategy and reduces API load
            time.sleep(60)
            
        except KeyboardInterrupt:
            # User pressed Ctrl+C to stop the bot
            print("\n🛑 Trading bot stopped by user.")
            print("💾 Saving final wallet state and price history...")
            save_wallet(wallet)              # Save current wallet state
            save_price_history(recent_prices)  # Save price history
            print("✅ All data saved. Bot stopped safely.")
            break
            
        except Exception as e:
            # Something unexpected went wrong - log it and keep trying
            dev_log(f"FATAL ERROR in main loop: {e}")
            print(f"❌ An unexpected error occurred: {e}")
            print("🔄 Bot will retry in 30 seconds...")
            time.sleep(30)  # Wait longer after errors

# ===========================================================================================
# PROGRAM ENTRY POINT - This runs when you start the script
# ===========================================================================================

if __name__ == "__main__":
    """
    This is the entry point of the program.
    When you run 'python TradingBot.py', this code executes first.
    """
    print("=" * 80)
    print("🚀 CRYPTOCURRENCY TRADING BOT STARTING UP")
    print("=" * 80)
    print(f"💰 Starting balance: ${LAUNCH_BALANCE:,.2f}")
    print(f"📈 Trading pairs: {', '.join(TRADING_PAIRS.keys())}")
    print(f"📊 Max DCA buys per coin: {MAX_DCA_BUYS}")
    print(f"🛡️ Stop-loss percentage: {STOP_LOSS_PCT*100:.1f}%")
    
    # Display EMA filter status at startup
    force_buy, force_sell, config_flags = read_thresholds()
    ema_status = "ENABLED" if config_flags.get("USE_EMA_FILTER", False) else "DISABLED"
    print(f"📈 EMA-5 Trend Filter: {ema_status}")
    print("=" * 80)
    
    # ✅ Now the HTTP session + helpers are already defined above,
    # so it's safe to run the health check here:
    try:
        diagnose_api_health()
    except Exception as health_err:
        print(f"⚠️ API health check failed: {health_err}")
        dev_log(f"API health check failed: {health_err}")

    main()
