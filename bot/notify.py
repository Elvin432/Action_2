import logging

import requests

from . import config

log = logging.getLogger(__name__)

_API_URL = "https://api.telegram.org/bot{token}/sendMessage"


def send(text):
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        log.warning("Telegram not configured, skipping message: %s", text)
        return
    try:
        resp = requests.post(
            _API_URL.format(token=config.TELEGRAM_BOT_TOKEN),
            data={
                "chat_id": config.TELEGRAM_CHAT_ID,
                "text": text,
                "parse_mode": "Markdown",
            },
            timeout=10,
        )
        if not resp.ok:
            log.error("Telegram send failed: %s %s", resp.status_code, resp.text)
    except requests.RequestException as exc:
        log.error("Telegram send error: %s", exc)


def _dir_label(direction):
    return "🔴 SHORT" if direction == "short" else "🟢 LONG"


def setup_detected(symbol, pattern):
    if not config.NOTIFY_SETUP_EVENTS:
        return
    send(
        f"🕵️ *4'lu formasyon tespit edildi* ({symbol})\n"
        f"Yon: {_dir_label(pattern['direction'])}\n"
        f"Kutu: {pattern['box_bottom']:.4f} - {pattern['box_top']:.4f}\n"
        f"Kalite: {'yuksek' if pattern['high_quality'] else 'normal'}\n"
        f"Onay (MSB) bekleniyor..."
    )


def setup_cancelled(symbol, setup):
    if not config.NOTIFY_SETUP_EVENTS:
        return
    send(
        f"❌ *Setup iptal* ({symbol})\n"
        f"Yon: {_dir_label(setup['direction'])}\n"
        f"Onay gelmeden fiyat kutuya temas etti."
    )


def setup_armed(symbol, setup):
    if not config.NOTIFY_SETUP_EVENTS:
        return
    send(
        f"✅ *Onaylandi (MSB), emir kuruldu* ({symbol})\n"
        f"Yon: {_dir_label(setup['direction'])}\n"
        f"Entry: {setup['entry']:.4f}\n"
        f"SL: {setup['sl']:.4f}\n"
        f"TP: {setup['tp']:.4f}\n"
        f"Fiyatin kutuya donmesi bekleniyor."
    )


def trade_active(symbol, setup):
    send(
        f"🚀 *ISLEM AKTIF* ({symbol})\n"
        f"Yon: {_dir_label(setup['direction'])}\n"
        f"Entry: {setup['entry']:.4f}\n"
        f"SL: {setup['sl']:.4f}\n"
        f"TP: {setup['tp']:.4f} (1:{config.RISK_REWARD:.0f} RR)"
    )


def trade_closed(symbol, setup, result):
    emoji = "🎯" if result == "TP" else "🛑"
    label = "TAKE PROFIT" if result == "TP" else "STOP LOSS"
    send(
        f"{emoji} *{label}* ({symbol})\n"
        f"Yon: {_dir_label(setup['direction'])}\n"
        f"Entry: {setup['entry']:.4f}\n"
        f"Kapanis: {setup['tp' if result == 'TP' else 'sl']:.4f}"
    )
