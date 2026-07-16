"""Setup lifecycle state machine.

PENDING  -> a 4-candle pattern was detected in the external range, waiting for
            confirmation (MSB: a candle closing beyond the pattern's own
            structure high/low).
CANCELLED-> price touched the box (candles 2-3 range) before confirmation
            arrived - setup invalidated.
ARMED    -> confirmed. A limit order sits at the box boundary (box_bottom for
            short, box_top for long), waiting for price to retrace into it.
ACTIVE   -> entry filled, waiting for TP or SL.
TP / SL  -> closed.

All checks operate on OHLC ranges of already-closed candles (no intrabar
tick data), so when a single candle's range could satisfy two conditions at
once we apply a fixed, documented tie-break (see comments below).
"""

from . import config


def touches_box(candle, box_top, box_bottom):
    return candle["low"] <= box_top and candle["high"] >= box_bottom


def update_pending(setup, candle):
    direction = setup["direction"]
    structure_high = setup["structure_high"]
    structure_low = setup["structure_low"]
    box_top = setup["box_top"]
    box_bottom = setup["box_bottom"]

    if direction == "short":
        confirmed = candle["close"] < structure_low
    else:
        confirmed = candle["close"] > structure_high

    # Confirmation on the same candle takes priority over an incidental box
    # touch in that same bar (the close is what defines confirmation).
    if confirmed:
        if direction == "short":
            entry = box_bottom
            sl = box_top
            risk = sl - entry
            tp = entry - config.RISK_REWARD * risk
        else:
            entry = box_top
            sl = box_bottom
            risk = entry - sl
            tp = entry + config.RISK_REWARD * risk
        return "ARMED", {"entry": entry, "sl": sl, "tp": tp}

    if touches_box(candle, box_top, box_bottom):
        return "CANCELLED", {}

    return "PENDING", {}


def update_armed(setup, candle):
    direction = setup["direction"]
    entry = setup["entry"]
    if direction == "short":
        filled = candle["high"] >= entry
    else:
        filled = candle["low"] <= entry
    if filled:
        return "ACTIVE", {}
    return "ARMED", {}


def update_active(setup, candle):
    direction = setup["direction"]
    sl = setup["sl"]
    tp = setup["tp"]
    if direction == "short":
        hit_sl = candle["high"] >= sl
        hit_tp = candle["low"] <= tp
    else:
        hit_sl = candle["low"] <= sl
        hit_tp = candle["high"] >= tp

    # If a single candle's range spans both SL and TP, assume SL first
    # (conservative - we can't know intrabar order from OHLC alone).
    if hit_sl:
        return "SL", {}
    if hit_tp:
        return "TP", {}
    return "ACTIVE", {}
