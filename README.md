# Ortulu Mum Trading Bot

OKX'ten (ccxt ile) mum verisi cekip, 4'lu "Ortulu Mum" swing formasyonunu tarayan,
onay geldikten sonra kurulan islemi Telegram'a bildiren bot. Bot gercek emir
acmaz / OKX hesabina baglanmaz - sadece Telegram'a sinyal/bildirim gonderir.

## Formasyon mantigi

4 ardisik mum (c1, c2, c3, c4) icin:

- **Renk dizisi:** Short (tepe) = Yesil-Yesil-Kirmizi-Kirmizi, Long (dip) = Kirmizi-Kirmizi-Yesil-Yesil.
- **Supurme sarti:** c1'in high'i (short) / low'u (long) 4 mumun en ucu OLMAMALI - baska bir mum (2. veya 3.) onu gecmis olmali.
- **Konteynir sarti:** Orta mumlarin (c2, c3) wickleri, disaridaki mumlarin (c1, c4) wicklerini asmamali. Body'lerinin de asmamasi "yuksek kalite" olarak isaretlenir.
- **Kutu:** c2 ve c3'un high/low'undan olusur.
- **External filtre:** Formasyon, son onaylanmis swing high/low'un DISINDA (external) olusmuyorsa sinyal sayilmaz (internal/range-ici olusumlar atlanir).

## Islem akisi

1. Formasyon external bolgede olustugunda **PENDING** olarak kaydedilir, hemen islem acilmaz.
2. **Onay (MSB):** Sonraki mumlardan biri, formasyonun kendi yapisal ucunu (short: 4 mumun en dusuk low'u, long: en yuksek high'i) **kapanisla** kirarsa onaylanir -> **ARMED** (kutu seviyesinden limit emir kurulur, SL kutunun karsi ucu, TP 1:2 RR).
3. **Iptal:** Onay gelmeden once fiyat kutuya (2-3. mum araligina) tekrar temas ederse setup **CANCELLED** olur.
4. Onaylandiktan sonra fiyat kutuya donup girise deginca **ACTIVE** olur -> Telegram bildirimi.
5. TP veya SL vurulunca **kapanir** -> Telegram bildirimi + sembol bazli istatistik (SQLite) guncellenir.

Not: Bir mumun araligi hem SL hem TP seviyesine ayni anda deginirse (yuksek volatilite),
sadece OHLC verisiyle intrabar sirasi bilinemedigi icin **SL onceliklidir** (kotumser varsayim).

## Kurulum

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # .env dosyasini kendi TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID ile doldurun
```

`.env` dosyasi `.gitignore` icinde - repoya asla pushlanmaz, gizli bilgileriniz git gecmisine girmez.

## Calistirma

```bash
python3 main.py            # botu surekli calistirir (Ctrl+C ile durur)
python3 main.py stats       # sembol bazli TP/SL istatistiklerini yazdirir
```

## Sunucuda surekli calistirma (systemd ornegi)

```ini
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
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ortulu-mum-bot
journalctl -u ortulu-mum-bot -f
```

## Ayarlar (.env)

| Degisken | Aciklama | Varsayilan |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | BotFather'dan alinan token | - |
| `TELEGRAM_CHAT_ID` | Bildirimlerin gidecegi chat/kanal id | - |
| `SYMBOLS` | Izlenecek semboller (ccxt formati, virgulle) | `BTC/USDT:USDT,ETH/USDT:USDT,SOL/USDT:USDT,BNB/USDT:USDT` |
| `TIMEFRAME` | Mum zaman dilimi | `1h` |
| `SWING_LOOKBACK` | External/internal ayrimi icin fraktal swing lookback (mum sayisi) | `5` |
| `RISK_REWARD` | TP:SL orani | `2` |
| `POLL_INTERVAL_SECONDS` | Yeni mum kontrolu icin bekleme suresi (saniye) | `60` |
| `NOTIFY_SETUP_EVENTS` | Formasyon tespit/onay/iptal bildirimleri de gonderilsin mi (aktif/TP/SL bildirimleri her zaman gider) | `true` |

## Bilinen varsayimlar / sinirlamalar

- Yalnizca kapanmis mumlar uzerinden calisir (o an olusmakta olan mum islenmez).
- MSB onayi, formasyonun kendi 4 mumluk yapisal ucunun kapanisla kirilmasi olarak tanimlandi. Farkli bir MSB/konfirmasyon tanimi istiyorsaniz `bot/setups.py` icindeki `update_pending` fonksiyonu guncellenmeli.
- Ayni mumda hem SL hem TP seviyesine deginilirse SL oncelikli sayilir.
- Armed durumdaki emir icin bir zaman asimi yok; fiyat kutuya donene kadar bekler.
