# Ortulu Mum Trading Bot

An algorithmic trading signal bot that fetches candlestick data from OKX (via `ccxt`), scans for the 4-candle **"Ortulu Mum" (Covered Candle)** swing formation, and sends real-time trade alerts to Telegram upon confirmation. The bot does not execute live orders or connect to an OKX account—it strictly sends signals and notifications via Telegram.

## Pattern Logic

For 4 consecutive closed candles (`c1`, `c2`, `c3`, `c4`):

* **Color Sequence:** Short (top) = `Green-Green-Red-Red`, Long (bottom) = `Red-Red-Green-Green`.
* **Sweep Condition:** The high (for short) or low (for long) of `c1` must **NOT** be the extreme of the 4 candles—another candle (`c2` or `c3`) must have swept past it.
* **Container Condition:** The wicks of the inner candles (`c2`, `c3`) must not exceed the wicks of the outer candles (`c1`, `c4`). If their bodies also stay within the outer candle bodies, the setup is flagged as **"High Quality"**.
* **Entry Box:** Defined by the high/low range of `c2` and `c3`.
* **External Liquidity Filter:** The formation is only valid if it occurs **outside** (external to) the last confirmed swing high/low. Internal/range-bound formations are ignored.

## Trade Lifecycle

1. **Detection (`PENDING`):** When a valid formation occurs in an external zone, it is saved as `PENDING` (no immediate trade).
2. **Confirmation / MSB (`ARMED`):** If a subsequent candle closes beyond the formation's own structural extreme (lowest low of the 4 candles for short; highest high for long), the Market Structure Break (MSB) is confirmed -> status moves to `ARMED` (limit entry set at the box level, SL at the opposite end of the box, TP at 1:2 RR).
3. **Invalidation (`CANCELLED`):** If price re-enters or touches the box (`c2`-`c3` range) before MSB confirmation occurs, the setup is marked `CANCELLED`.
4. **Execution (`ACTIVE`):** Once confirmed (`ARMED`), when price pulls back and touches the entry box, the trade becomes `ACTIVE` -> triggers a Telegram alert.
5. **Exit (`CLOSED`):** When either TP or SL is hit, the trade closes -> triggers a Telegram alert and updates symbol-level statistics in SQLite.

> **Note:** If a single candle's range touches both SL and TP levels simultaneously (due to high volatility), **SL takes priority** as a conservative assumption since intrabar price sequence cannot be determined from OHLC data alone.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Fill in your TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
Variable,Description,Default
TELEGRAM_BOT_TOKEN,Telegram bot token obtained from @BotFather,-
TELEGRAM_CHAT_ID,Target chat or channel ID for alerts,-
SYMBOLS,Comma-separated trading pairs (ccxt format),"BTC/USDT:USDT,ETH/USDT:USDT,SOL/USDT:USDT,BNB/USDT:USDT"
TIMEFRAME,Candlestick timeframe,1h
SWING_LOOKBACK,Fractal swing lookback (candles) for external/internal filtering,5
RISK_REWARD,Take-Profit to Stop-Loss ratio (TP:SL),2
POLL_INTERVAL_SECONDS,Polling interval in seconds for checking new candles,60
NOTIFY_SETUP_EVENTS,Send alerts for setup detection/confirmation/cancellation (ACTIVE/TP/SL always notify),true
# /etc/systemd/system/ortulu-mum-bot.service
[Unit]
Description=Ortulu Mum Trading Bot
After=network.target

[Service]
WorkingDirectory=/opt/ortulu-mum-bot
ExecStart=/opt/ortulu-mum-bot/.venv/bin/python3 main.py
Restart=always
RestartSec=10
EnvironmentFile=/opt/ortulu-mum-bot/.env

[Install]
WantedBy=multi-user.target
sudo systemctl daemon-reload
sudo systemctl enable --now ortulu-mum-bot
journalctl -u ortulu-mum-bot -f

Roadmap
[ ] Web Dashboard: Lightweight web interface (FastAPI) connected to SQLite to monitor live PENDING / ARMED / ACTIVE setups, trade history, and symbol-level win-rate metrics in real time.

[ ] Futures Execution: Modular execution engine supporting automated position sizing, leverage management, and live/testnet futures order routing across ccxt-compatible exchanges.

[ ] Vectorized Backtesting: Historical strategy validation module accounting for trading fees and slippage.
