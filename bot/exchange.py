import ccxt

from . import config


def build_exchange():
    exchange_class = getattr(ccxt, config.EXCHANGE_ID)
    return exchange_class({"enableRateLimit": True})


def fetch_closed_candles(exchange, symbol, timeframe, limit):
    """Fetch OHLCV and drop the last (still-forming) candle."""
    raw = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    candles = [
        {"ts": ts, "open": o, "high": h, "low": l, "close": c, "volume": v}
        for ts, o, h, l, c, v in raw
    ]
    if len(candles) < 2:
        return []
    return candles[:-1]
