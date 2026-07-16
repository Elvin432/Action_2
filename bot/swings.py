def find_swings(candles, lookback):
    """Fractal swing points: a candle is a confirmed swing high/low if it is the
    strict extreme among `lookback` candles on both sides.

    Returns a list of (index, 'high'|'low', price) tuples.
    """
    swings = []
    n = len(candles)
    for i in range(lookback, n - lookback):
        window = candles[i - lookback : i + lookback + 1]
        highs = [c["high"] for c in window]
        lows = [c["low"] for c in window]

        if candles[i]["high"] == max(highs) and highs.count(candles[i]["high"]) == 1:
            swings.append((i, "high", candles[i]["high"]))
        if candles[i]["low"] == min(lows) and lows.count(candles[i]["low"]) == 1:
            swings.append((i, "low", candles[i]["low"]))
    return swings


def last_swing_before(swings, index, kind):
    """Most recent confirmed swing of `kind` strictly before candle `index`."""
    candidates = [s for s in swings if s[0] < index and s[1] == kind]
    if not candidates:
        return None
    return max(candidates, key=lambda s: s[0])
