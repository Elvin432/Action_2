"""4-candle 'Ortulu Mum' pattern detection.

Sequence (oldest -> newest): c1, c2, c3, c4.

Short (top / distribution) setup:
    - colors: green, green, red, red
    - c1's high must NOT be the highest of the four (a later candle must sweep
      above it - otherwise the pattern is invalidated).
    - the middle candles' (c2, c3) lows must not undercut the outer candles'
      (c1, c4) lows - the reaction sits contained above the outer lows.
    - "high_quality" flag: middle lows stay above the outer candles' *bodies*,
      not just their wicks - a cleaner version of the same pattern.

Long (bottom / accumulation) setup is the exact mirror image.

A raw pattern only becomes a tradeable setup if it forms in the "external"
range - i.e. beyond the most recent confirmed swing high/low - rather than in
the middle ("internal") of the recent trading range.
"""

from .swings import find_swings, last_swing_before


def _is_green(c):
    return c["close"] > c["open"]


def _is_red(c):
    return c["close"] < c["open"]


def detect_raw_pattern(c1, c2, c3, c4):
    if _is_green(c1) and _is_green(c2) and _is_red(c3) and _is_red(c4):
        direction = "short"
    elif _is_red(c1) and _is_red(c2) and _is_green(c3) and _is_green(c4):
        direction = "long"
    else:
        return None

    structure_high = max(c1["high"], c2["high"], c3["high"], c4["high"])
    structure_low = min(c1["low"], c2["low"], c3["low"], c4["low"])
    box_top = max(c2["high"], c3["high"])
    box_bottom = min(c2["low"], c3["low"])

    if direction == "short":
        if c1["high"] >= max(c2["high"], c3["high"], c4["high"]):
            return None  # c1 must be swept, not be the extreme itself
        outer_low = min(c1["low"], c4["low"])
        inner_low = min(c2["low"], c3["low"])
        if inner_low < outer_low:
            return None
        outer_body_bottom = max(
            min(c1["open"], c1["close"]), min(c4["open"], c4["close"])
        )
        high_quality = inner_low >= outer_body_bottom
    else:
        if c1["low"] <= min(c2["low"], c3["low"], c4["low"]):
            return None
        outer_high = max(c1["high"], c4["high"])
        inner_high = max(c2["high"], c3["high"])
        if inner_high > outer_high:
            return None
        outer_body_top = min(
            max(c1["open"], c1["close"]), max(c4["open"], c4["close"])
        )
        high_quality = inner_high <= outer_body_top

    return {
        "direction": direction,
        "box_top": box_top,
        "box_bottom": box_bottom,
        "structure_high": structure_high,
        "structure_low": structure_low,
        "high_quality": high_quality,
    }


def find_new_pattern(candles, swing_lookback):
    """Look for a fresh 4-candle pattern ending at the last closed candle."""
    n = len(candles)
    if n < 4:
        return None

    i1, i4 = n - 4, n - 1
    raw = detect_raw_pattern(candles[i1], candles[i1 + 1], candles[i1 + 2], candles[i4])
    if raw is None:
        return None

    swings = find_swings(candles[: i1 + 1], swing_lookback)
    if raw["direction"] == "short":
        ref = last_swing_before(swings, i1, "high")
        if ref is None or raw["structure_high"] <= ref[2]:
            return None  # not beyond the last swing high -> internal, skip
    else:
        ref = last_swing_before(swings, i1, "low")
        if ref is None or raw["structure_low"] >= ref[2]:
            return None

    return {
        **raw,
        "start_index": i1,
        "end_index": i4,
        "end_ts": candles[i4]["ts"],
    }
