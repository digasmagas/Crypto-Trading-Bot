# ?? Advanced Cryptocurrency Trading Bot

## Project Overview

This is a sophisticated, fully-automated cryptocurrency trading bot that uses advanced technical analysis to trade 16 different cryptocurrency pairs on the Kraken exchange. The bot implements a conservative Dollar Cost Averaging (DCA) strategy with RSI crossover signals, dynamic profit targets, and comprehensive risk management.

### Key Features
- **RSI Crossover Strategy**: Buys when RSI crosses up from oversold levels, indicating potential price reversals
- **16 Trading Pairs**: BTC, ETH, LTC, SOL, CRO, DOGE, XRP, LINK, ADA, AVAX, DOT, ATOM, ARB, OP, SUI, TON
- **Conservative Position Sizing**: Maximum 12% portfolio per trade, adaptive sizing based on RSI levels
- **Fee-Aware Calculations**: All profit/loss calculations account for Kraken's 0.26% trading fees
- **Dynamic Profit Targets**: Profit thresholds adjust based on market volatility and conditions
- **EMA-5 Trend Filter**: Optional trend confirmation using 5-period Exponential Moving Average
- **Advanced Risk Management**: Stop-loss protection, trailing stops, and cash ratio requirements
- **Comprehensive Logging**: Detailed trade logs and technical debugging information

## ?? Project Structure

```
TradingBot/
??? TradingBot.py                 # Main trading bot (2071+ lines)
??? backup_restore.py             # Backup and restore system
??? create_complete_backup.py     # Complete backup creator
??? simple_code_backup.py         # Code-only backup utility
??? reset_wallet.py               # Wallet reset utility
??? config.txt                    # Configuration file with trading parameters
??? wallet.json                   # Current wallet state and positions
??? price_history.json            # Historical price data for RSI calculations
??? trade_log.txt                 # Trading activity log
??? dev_log.txt                   # Technical debugging log
??? emergency_restore.py          # Emergency restoration script
??? RESTORE_INSTRUCTIONS.txt      # Backup restoration guide
??? PROJECT_DOCUMENTATION.md      # This documentation file
```

## ?? Core Trading Strategy

### RSI Crossover Strategy
The bot uses a sophisticated RSI (Relative Strength Index) crossover strategy:

1. **RSI Calculation**: 14-period RSI calculated every loop (60-second intervals)
2. **Adaptive Thresholds**: RSI thresholds adjust based on market volatility:
   - High volatility (>10%): RSI threshold of 35
   - Medium volatility (5-10%): RSI threshold of 30  
   - Low volatility (<5%): RSI threshold of 25
3. **Crossover Detection**: Buys when RSI crosses UP through the adaptive threshold
4. **Trend Confirmation**: Optional EMA-5 filter confirms upward price momentum

### Dollar Cost Averaging (DCA)
- **Maximum 5 DCA buys** per coin before requiring a profitable sell
- **Conservative sizing**: 2-8% of portfolio per buy based on RSI oversold levels
- **Buy cooldown**: 15-minute minimum between buys for the same coin
- **Cash protection**: 5th DCA buy requires maintaining 20% cash ratio

### Risk Management
- **Stop-Loss**: 5% below average buy price
- **Trailing Stops**: Activate at 3-4% profit, lock in gains
- **Dynamic Profit Targets**: Adjust based on market volatility
- **Circuit Breakers**: Temporarily pause problematic trading pairs

## ?? Position Sizing Strategy

The bot uses a conservative, adaptive position sizing system:

### RSI-Based Sizing
- **RSI < 20**: 8% of portfolio (very oversold)
- **RSI < 25**: 6% of portfolio (heavily oversold)
- **RSI < 30**: 4% of portfolio (oversold)
- **RSI ? 30**: 2% of portfolio (not oversold)

### Market Sentiment Adjustments
- **PANIC_BUY** (4+ coins oversold): Increase sizing by 25%
- **BEARISH** (2-3 coins oversold): Normal sizing
- **NEUTRAL** (0-1 coins oversold): Standard conservative sizing

### Safety Limits
- **Maximum single trade**: 12% of total portfolio
- **Cash protection**: Never spend more cash than available
- **5th DCA guard**: Requires 20% minimum cash ratio

## ?? Technical Indicators

### RSI (Relative Strength Index)
- **Period**: 14 periods
- **Oversold**: < 30 (buying opportunity)
- **Overbought**: > 70 (avoid buying)
- **Peak selling**: > 80 (take profits if profitable)

### EMA-5 Filter (Optional)
- **5-period Exponential Moving Average**
- **Purpose**: Trend confirmation for buy signals
- **Logic**: Only buy if price is above EMA-5 (upward momentum)
- **Configuration**: Enable with `USE_EMA_FILTER=TRUE` in config.txt

### Market Sentiment Analysis
- **Oversold count**: Tracks how many coins have RSI < 30
- **Sentiment levels**:
  - PANIC_BUY: ?4 oversold coins
  - BEARISH: 2-3 oversold coins  
  - NEUTRAL: 0-1 oversold coins

## ??? Risk Management Features

### Stop-Loss Protection
- **Trigger**: Price drops 5% below average buy price
- **Purpose**: Prevent large losses during market crashes
- **Precision**: Uses current live price for accurate calculation

### Trailing Stop-Loss
- **Activation**: When position shows 3-4% profit (varies by volatility)
- **Mechanism**: Follows price up, sells if drops 1% from peak
- **Fee-aware**: Only triggers if still profitable after all fees

### Dynamic Profit Targets
Profit targets adjust based on market conditions:

#### High Volatility Markets (>8%)
- RSI peak sell: 1.0% profit after fees
- DCA max exit: 2.0% profit after fees
- Trailing activation: 3.0% profit

#### Normal/Low Volatility Markets
- RSI peak sell: 1.5% profit after fees
- DCA max exit: 2.8% profit after fees
- Trailing activation: 4.0% profit

#### Market Panic Conditions
- RSI peak sell: 1.2% profit after fees  
- DCA max exit: 2.2% profit after fees
- Quick profit-taking to capitalize on volatility

## ?? Trading Pairs Configuration

The bot supports 16 major cryptocurrency pairs:

```python
TRADING_PAIRS = {
    "BTC": {"kraken_pair": "XXBTZUSD", "quote_symbol": "USD"},    # Bitcoin
    "ETH": {"kraken_pair": "XETHZUSD", "quote_symbol": "USD"},    # Ethereum
    "LTC": {"kraken_pair": "XLTCZUSD", "quote_symbol": "USD"},    # Litecoin
    "SOL": {"kraken_pair": "SOLUSD", "quote_symbol": "USD"},      # Solana
    "CRO": {"kraken_pair": "CROUSD", "quote_symbol": "USD"},      # Crypto.com
    "DOGE": {"kraken_pair": "XDGUSD", "quote_symbol": "USD"},     # Dogecoin
    "XRP": {"kraken_pair": "XXRPZUSD", "quote_symbol": "USD"},    # Ripple
    "LINK": {"kraken_pair": "LINKUSD", "quote_symbol": "USD"},    # Chainlink
    "ADA": {"kraken_pair": "ADAUSD", "quote_symbol": "USD"},      # Cardano
    "AVAX": {"kraken_pair": "AVAXUSD", "quote_symbol": "USD"},    # Avalanche
    "DOT": {"kraken_pair": "DOTUSD", "quote_symbol": "USD"},      # Polkadot
    "ATOM": {"kraken_pair": "ATOMUSD", "quote_symbol": "USD"},    # Cosmos
    "ARB": {"kraken_pair": "ARBUSD", "quote_symbol": "USD"},      # Arbitrum
    "OP": {"kraken_pair": "OPUSD", "quote_symbol": "USD"},       # Optimism
    "SUI": {"kraken_pair": "SUIUSD", "quote_symbol": "USD"},     # Sui
    "TON": {"kraken_pair": "TONUSD", "quote_symbol": "USD"}      # Toncoin
}
```

## ?? Configuration Options

### config.txt Settings

```ini
# Enable EMA-5 Trend Filter for better buy timing
USE_EMA_FILTER=TRUE

# Manual Buy Thresholds (leave empty for auto-calculation)
BTC_BUY_THRESHOLD=
ETH_BUY_THRESHOLD=

# Force Buy Thresholds (uncomment to force buy at specific prices)
#BTC_FORCE_BUY_THRESHOLD=95000
#ETH_FORCE_BUY_THRESHOLD=3500

# Force Sell (uncomment to force sell immediately)
#BTC_FORCE_SELL=TRUE
#ETH_FORCE_SELL=TRUE

# Trading Parameters
MAX_DCA_COUNT=5
STOP_LOSS_PERCENT=0.05
PROFIT_TARGET_PERCENT=0.015
```

### Key Constants

```python
MAX_DCA_BUYS = 5                    # Maximum DCA buys per coin
LAUNCH_BALANCE = 10000.0            # Starting balance ($10,000)
TRADING_FEE_PCT = 0.0026           # Kraken trading fee (0.26%)
MIN_PROFIT_THRESHOLD = 0.015        # Minimum 1.5% profit threshold
RSI_PEAK_THRESHOLD = 80             # RSI level for peak selling
MIN_BUY_COOLDOWN_SECS = 15 * 60    # 15-minute buy cooldown
STOP_LOSS_PCT = 0.05               # 5% stop-loss below average buy
FIFTH_DCA_MIN_CASH_RATIO = 0.20    # 20% cash required for 5th DCA
```

## ?? API Integration

### Kraken Exchange API
- **Base URL**: https://api.kraken.com/0/public
- **Rate Limiting**: 0.3 second delay between API calls
- **Retry Logic**: 3 retries with exponential backoff
- **Timeout**: 15 seconds per request
- **Circuit Breakers**: Temporarily pause problematic pairs after 4 consecutive failures

### HTTP Session Configuration
```python
DEFAULT_HEADERS = {
    'User-Agent': 'TradingBot/1.0 (Kraken fetcher) Python requests',
    'Accept': 'application/json',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive',
}
```

### Price Caching
- **Cache Duration**: 10 seconds
- **Purpose**: Reduce API calls and improve performance
- **Cleanup**: Automatic removal of expired entries

## ?? Data Management

### Wallet State (wallet.json)
Tracks all trading positions and cash:
```json
{
  "cash_balance": 7793.45,
  "assets": {
    "BTC": {
      "coin_balance": 0.003623,
      "dca_count": 1,
      "average_buy_price": 115962.3,
      "stop_loss_price": 110164.18,
      "trailing_active": false,
      "last_buy_ts": 1757762993
    }
  }
}
```

### Price History (price_history.json)
Maintains recent price data for RSI calculations:
- **Storage**: Last 50 prices per coin
- **Purpose**: RSI calculation and trend analysis
- **Persistence**: Survives bot restarts

### Trading Logs
- **trade_log.txt**: All buy/sell transactions with timestamps
- **dev_log.txt**: Technical details, API calls, and debugging info

## ????? Getting Started

### Prerequisites
```bash
pip install requests numpy urllib3
```

### Installation
1. Clone or download the project files
2. Ensure all Python dependencies are installed
3. Configure `config.txt` with your preferences
4. Run the bot: `python TradingBot.py`

### First Run
- Bot creates `wallet.json` with $10,000 starting balance
- Begins collecting price history for RSI calculations
- Starts automated trading after 15 price points collected (15 minutes)

## ?? Manual Override Commands

### Force Buy Commands
```ini
# Buy BTC when price hits $95,000
BTC_FORCE_BUY_THRESHOLD=95000

# Buy ETH when price hits $3,500
ETH_FORCE_BUY_THRESHOLD=3500
```

### Force Sell Commands
```ini
# Immediately sell all BTC
BTC_FORCE_SELL=TRUE

# Immediately sell all ETH
ETH_FORCE_SELL=TRUE
```

### Configuration Flags
```ini
# Enable EMA-5 trend filter
USE_EMA_FILTER=TRUE
```

## ?? Backup and Recovery

### Automated Backup System
The project includes comprehensive backup utilities:

1. **backup_restore.py**: Full system backup with versioning
2. **create_complete_backup.py**: Single-file complete backup
3. **simple_code_backup.py**: Code-only backup (no positions)
4. **emergency_restore.py**: Standalone emergency restoration

### Backup Types

#### Complete System Backup
- Includes all files: code, wallet, config, price history
- Timestamped with full restoration instructions
- Created with: `python backup_restore.py backup`

#### Code-Only Backup
- Only bot code and utilities (no trading positions)
- Perfect for code versioning and clean deployments
- Created with: `python simple_code_backup.py`

#### Emergency Backup
- Self-contained restoration script
- Embeds complete bot code within the backup file
- Run anytime to restore full functionality

## ?? Performance Monitoring

### Portfolio Display
The bot provides real-time portfolio status:

```
[2025-01-13 14:30:00] === Portfolio Status ===
BTC   $116080.10 (+0.10%)  DCA:1/5    RSI: 45.2
ETH   $4528.81   (+2.50%)  DCA:0/5    RSI: 52.1
...

BTC: $420.15      |ETH: $0.00        |LTC: $0.00
CRO: $409.87      |ARB: $418.43      |OP: $420.12
...

Cash:$7,793.45 |Coins:$2,206.55 |Total:$10,000.00
?? Net P/L since launch: $0.00 (+0.00%)
```

### Key Metrics
- **Individual coin P/L**: Real-time profit/loss per position
- **DCA progress**: Current DCA count vs maximum (1/5)
- **RSI values**: Current RSI for each coin
- **Trailing stops**: "T" indicator when active
- **EMA filter**: "E" indicator when enabled
- **Portfolio totals**: Cash, coin values, and total portfolio value
- **Net performance**: Overall profit/loss since launch

## ?? Advanced Features

### Circuit Breaker System
Automatically pauses problematic trading pairs:
- **Trigger**: 4 consecutive API failures
- **Duration**: 5-minute pause
- **Auto-resume**: Automatic resumption after timeout
- **Health monitoring**: Continuous API health diagnostics

### Smart Re-entry Thresholds
After selling, the bot sets intelligent buy-back levels:
- **High RSI (>70)**: Conservative re-entry (1% below sell price)
- **Low RSI (<40)**: Aggressive re-entry (3% below sell price)
- **Normal RSI**: Balanced re-entry (2% below sell price)

### Volatility-Adaptive Thresholds
Buy thresholds adjust automatically based on recent price volatility:
- **High volatility (>8%)**: 2.5% threshold (catch bigger dips)
- **Medium volatility (4-8%)**: 1.5% threshold (balanced approach)
- **Low volatility (<4%)**: 0.8% threshold (precise entries)

### Fee-Aware Profit Calculations
All profit/loss calculations account for both buy and sell fees:
```python
# True cost basis including buy fee
cost_basis_incl_buy_fee = (avg_buy_price * coin_balance) / (1 - TRADING_FEE_PCT)

# Real profit after all fees
real_profit_after_fees = usd_earned - cost_basis_incl_buy_fee
```

## ??? Technical Architecture

### Main Components

1. **TradingDecision Class**: Centralized trading logic
2. **Price Fetching**: Robust API integration with error handling
3. **Technical Analysis**: RSI, EMA, volatility calculations
4. **Risk Management**: Stop-loss, trailing stops, position sizing
5. **Portfolio Management**: Wallet state, trade execution, logging
6. **Backup System**: Multiple backup and recovery options

### Key Functions

#### Trading Execution
- `perform_buy()`: Execute buy orders with DCA strategy
- `perform_sell()`: Execute sell orders with profit calculations
- `check_sell_conditions()`: Evaluate all sell triggers
- `process_asset_trading()`: Main trading loop per asset

#### Technical Analysis
- `calculate_rsi()`: 14-period RSI calculation
- `calculate_ema()`: Exponential moving average
- `get_market_sentiment()`: Overall market condition analysis
- `calculate_current_volatility()`: Volatility measurement

#### Risk Management
- `update_stop_loss_price()`: Dynamic stop-loss management
- `activate_trailing_stop()`: Trailing stop activation
- `update_trailing_high()`: Trailing stop price tracking

## ?? Monitoring and Debugging

### Log Analysis
- **Trade Log**: All transactions with timestamps and profit calculations
- **Dev Log**: Technical details, API calls, RSI calculations, decision logic
- **Console Output**: Real-time portfolio status and trade notifications

### Health Monitoring
- **API Health Checks**: System status verification before trading
- **Circuit Breaker Status**: Track paused trading pairs
- **Price Cache Management**: Monitor API call efficiency
- **Latency Tracking**: API response time monitoring

### Debug Markers
The bot uses colored emoji markers in dev logs:
- ?? **BUY**: Buy transactions executed
- ?? **SELL**: Sell transactions executed  
- ?? **BLOCK**: Blocked trades (circuit breakers, cooldowns)
- ?? **STOP**: Stop-loss triggers
- ?? **TRAIL**: Trailing stop activity
- ?? **RSI**: RSI-based decisions
- ?? **INFO**: General information

## ?? Safety Features

### Multi-Layer Protection
1. **Conservative Position Sizing**: Never risk more than 12% per trade
2. **Cash Ratio Protection**: Maintain minimum cash reserves
3. **Buy Cooldowns**: Prevent rapid consecutive purchases
4. **Fee-Aware Profits**: Account for all trading costs
5. **Circuit Breakers**: Pause problematic pairs automatically
6. **Stop-Loss Protection**: Emergency loss prevention
7. **Trailing Stops**: Lock in profits as prices rise

### Error Handling
- **API Failures**: Graceful degradation with retry logic
- **Network Issues**: Automatic reconnection and caching
- **Data Corruption**: Wallet backup and recovery
- **Calculation Errors**: Safe defaults and logging
- **Exchange Issues**: Circuit breakers and health monitoring

## ?? Educational Value

### Learning Concepts
This bot demonstrates:
- **Technical Analysis**: RSI, EMA, volatility measurement
- **Risk Management**: Stop-losses, position sizing, diversification
- **API Integration**: RESTful APIs, error handling, rate limiting
- **Data Persistence**: JSON storage, backup strategies
- **Algorithm Design**: State machines, decision trees, optimization
- **Financial Engineering**: Fee calculations, profit analysis, portfolio theory

### Beginner-Friendly Features
- **Extensive Comments**: Over 500 lines of educational comments
- **Clear Structure**: Organized into logical sections
- **Step-by-Step Logic**: Each decision clearly documented
- **Visual Feedback**: Real-time portfolio display
- **Safety First**: Conservative defaults and multiple safeguards

## ?? Future Enhancements

### Potential Improvements
- **Multi-Exchange Support**: Binance, Coinbase Pro integration
- **Advanced Indicators**: MACD, Bollinger Bands, Stochastic RSI
- **Machine Learning**: Price prediction models
- **Portfolio Rebalancing**: Automatic allocation adjustments
- **Tax Reporting**: Trade history export for tax purposes
- **Mobile Notifications**: SMS/Email trade alerts
- **Web Dashboard**: Real-time monitoring interface

### Scalability Options
- **Database Integration**: PostgreSQL/MongoDB for large-scale data
- **Cloud Deployment**: AWS/GCP hosting for 24/7 operation
- **Multi-Asset Classes**: Stocks, forex, commodities
- **Institutional Features**: Larger position sizes, custom strategies

## ?? Important Disclaimers

### Trading Risks
- **No Guarantees**: Past performance doesn't guarantee future results
- **Market Risk**: Cryptocurrency markets are highly volatile
- **Technical Risk**: Software bugs or API failures can cause losses
- **Regulatory Risk**: Cryptocurrency regulations may change
- **Exchange Risk**: Exchange hacks or closures can affect funds

### Recommended Usage
- **Paper Trading**: Test thoroughly before using real money
- **Small Amounts**: Start with amounts you can afford to lose
- **Continuous Monitoring**: Regularly check bot performance
- **Stay Informed**: Keep up with market news and developments
- **Risk Management**: Never invest more than you can afford to lose

### Technical Limitations
- **Simulation Only**: This bot operates on simulated funds by default
- **Kraken Only**: Currently only supports Kraken exchange
- **USD Pairs**: Only trades cryptocurrency/USD pairs
- **No Leverage**: Spot trading only, no margin or futures

## ?? Support and Maintenance

### Getting Help
1. Check the comprehensive comments in `TradingBot.py`
2. Review log files (`trade_log.txt`, `dev_log.txt`)
3. Verify configuration in `config.txt`
4. Use backup and recovery tools if needed

### Regular Maintenance
- **Monitor Performance**: Check daily profits and losses
- **Update Configuration**: Adjust settings based on market conditions
- **Backup Regularly**: Use provided backup utilities
- **Log Analysis**: Review trading decisions and improve strategy
- **Version Control**: Keep code backups before making changes

---

## ?? Project Statistics

- **Total Lines of Code**: 2,071+ lines
- **Trading Pairs**: 16 major cryptocurrencies
- **Technical Indicators**: 3 (RSI, EMA, Volatility)
- **Risk Management Features**: 7 layers of protection
- **Backup Systems**: 4 different backup strategies
- **Configuration Options**: 20+ customizable parameters
- **Log Categories**: 7 different event types
- **Safety Checks**: 15+ validation layers

---

*This documentation represents a comprehensive guide to understanding and using the Advanced Cryptocurrency Trading Bot. The bot is designed for educational purposes and includes extensive safety features to protect users from significant losses. Always trade responsibly and never invest more than you can afford to lose.*