import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _get_list(name, default):
    raw = os.getenv(name)
    if not raw:
        return default
    return [s.strip() for s in raw.split(",") if s.strip()]


TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

EXCHANGE_ID = os.getenv("EXCHANGE_ID", "okx")
SYMBOLS = _get_list(
    "SYMBOLS",
    ["BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT", "BNB/USDT:USDT"],
)
TIMEFRAME = os.getenv("TIMEFRAME", "1h")

SWING_LOOKBACK = int(os.getenv("SWING_LOOKBACK", "5"))
RISK_REWARD = float(os.getenv("RISK_REWARD", "2"))
OHLCV_FETCH_LIMIT = int(os.getenv("OHLCV_FETCH_LIMIT", "200"))
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))
NOTIFY_SETUP_EVENTS = os.getenv("NOTIFY_SETUP_EVENTS", "true").lower() == "true"

DB_PATH = os.getenv("DB_PATH", os.path.join(BASE_DIR, "data", "trades.db"))
