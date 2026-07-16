import sys

from bot import store
from bot.runner import run_forever


def print_stats():
    store.init_db()
    stats = store.all_symbols_stats()
    if not stats:
        print("Henuz kapanmis islem yok.")
        return
    print(f"{'Sembol':<20}{'TP':<6}{'SL':<6}{'Toplam':<8}{'Win %'}")
    for symbol, counts in stats.items():
        tp = counts.get("TP", 0)
        sl = counts.get("SL", 0)
        total = tp + sl
        win_rate = (tp / total * 100) if total else 0.0
        print(f"{symbol:<20}{tp:<6}{sl:<6}{total:<8}{win_rate:.1f}%")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        print_stats()
    else:
        run_forever()
