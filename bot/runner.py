import logging
import time

from . import config, notify, store
from .exchange import build_exchange, fetch_closed_candles
from .patterns import find_new_pattern
from .setups import update_active, update_armed, update_pending

log = logging.getLogger(__name__)


def process_symbol(exchange, symbol):
    candles = fetch_closed_candles(exchange, symbol, config.TIMEFRAME, config.OHLCV_FETCH_LIMIT)
    if len(candles) < config.SWING_LOOKBACK * 2 + 4:
        log.warning("%s: not enough candle history yet", symbol)
        return

    last_ts = candles[-1]["ts"]
    if store.get_last_candle_ts(symbol) == last_ts:
        return  # no new closed candle since last check

    new_candle = candles[-1]

    for setup in store.get_open_setups(symbol):
        status = setup["status"]
        if status == "PENDING":
            new_status, fields = update_pending(setup, new_candle)
        elif status == "ARMED":
            new_status, fields = update_armed(setup, new_candle)
        elif status == "ACTIVE":
            new_status, fields = update_active(setup, new_candle)
        else:
            continue

        if new_status == status:
            continue

        merged = {**setup, **fields}
        store.update_setup(setup["id"], new_status, fields)
        log.info("%s: setup %s %s -> %s", symbol, setup["id"], status, new_status)

        if new_status == "CANCELLED":
            notify.setup_cancelled(symbol, merged)
        elif new_status == "ARMED":
            notify.setup_armed(symbol, merged)
        elif new_status == "ACTIVE":
            notify.trade_active(symbol, merged)
        elif new_status in ("TP", "SL"):
            notify.trade_closed(symbol, merged, new_status)

    pattern = find_new_pattern(candles, config.SWING_LOOKBACK)
    if pattern and not store.pattern_exists(symbol, pattern["end_ts"]):
        store.create_setup(symbol, pattern)
        log.info("%s: new pattern detected (%s) @ %s", symbol, pattern["direction"], pattern["end_ts"])
        notify.setup_detected(symbol, pattern)

    store.set_last_candle_ts(symbol, last_ts)


def run_forever():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    store.init_db()
    exchange = build_exchange()

    log.info(
        "Bot basladi. Semboller=%s Zaman dilimi=%s Poll=%ss",
        config.SYMBOLS,
        config.TIMEFRAME,
        config.POLL_INTERVAL_SECONDS,
    )

    while True:
        for symbol in config.SYMBOLS:
            try:
                process_symbol(exchange, symbol)
            except Exception:
                log.exception("%s: islem sirasinda hata", symbol)
        time.sleep(config.POLL_INTERVAL_SECONDS)
