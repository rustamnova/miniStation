# miniStation

Shop  https://aliexpress.ru/item/1005010582914543.html?spm=a2g2w.orderdetail.0.0.72144aa6DFPcFr&sku_id=12000056409577869

`miniStation` turns a GeekMagic SmallTV Ultra into a rotating crypto display.
It renders 240x240 cards for selected coins, uploads them to the device album,
and lets the device rotate them automatically.

No API keys are required. Market data comes from the public CoinGecko API.

## What it does

- renders one card per coin
- uploads the cards to `/image/` on the device
- enables Photo Album mode with autoplay
- refreshes the album every 5 minutes
- runs silently in the background on Windows through Task Scheduler

The default coin set is:

- Bitcoin
- Ethereum
- XRP
- BNB
- Solana
- Dogecoin

## Device support

This project was built for:

- GeekMagic SmallTV Ultra
- firmware family: `smalltv-ultra`
- album upload endpoint: `POST /doUpload?dir=/image/`

Reference firmware project:
[GeekMagicClock/smalltv-ultra](https://github.com/GeekMagicClock/smalltv-ultra)

## Clean setup on a new PC

1. Install Python 3.11 or newer.
2. Clone this repository.
3. Install dependencies:

```powershell
py -3 -m pip install -r requirements.txt
```

4. Copy `config.example.json` to `config.json`.
5. Edit `config.json` and set your device IP.
6. Run one sync:

```powershell
.\run_once.ps1 --clear-remote
```

7. If everything looks good, install the background task:

```powershell
.\install_task.ps1
```

## Configuration

Example `config.json`:

```json
{
  "device_url": "http://192.168.1.123",
  "currency": "usd",
  "album_seconds": 5,
  "refresh_seconds": 300,
  "coins": [
    "bitcoin",
    "ethereum",
    "ripple",
    "binancecoin",
    "solana",
    "dogecoin"
  ],
  "output_dir": "cards",
  "mode": "album"
}
```

Fields:

- `device_url`: local device address
- `currency`: `usd`, `eur`, or `rub`
- `album_seconds`: how long each card stays on screen
- `refresh_seconds`: how often the PC regenerates the album
- `coins`: CoinGecko coin ids
- `output_dir`: local folder for generated JPG cards

## Commands

Run one update:

```powershell
.\run_once.ps1
```

Run a foreground loop:

```powershell
.\run_loop.ps1
```

Install hidden background updates:

```powershell
.\install_task.ps1
```

Remove the scheduled task:

```powershell
.\uninstall_task.ps1
```

## Public repo notes

- `config.json` is ignored and should stay local.
- Generated images are ignored.
- No API tokens or private credentials are required.
