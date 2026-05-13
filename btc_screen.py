#!/usr/bin/env python3
"""Render crypto market cards and upload them to GeekMagic SmallTV Ultra."""

from __future__ import annotations

import argparse
import json
import math
import mimetypes
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


DEFAULT_DEVICE = ""
COINGECKO_BASE = "https://api.coingecko.com/api/v3"
IMAGE_SIZE = 240
DEFAULT_COIN_IDS = ("bitcoin", "ethereum", "ripple", "binancecoin", "solana", "dogecoin")
DEFAULT_CONFIG = Path(__file__).with_name("config.json")
CARD_FILENAMES = {
    "BTC": "01-btc.jpg",
    "ETH": "02-eth.jpg",
    "XRP": "03-xrp.jpg",
    "BNB": "04-bnb.jpg",
    "SOL": "05-sol.jpg",
    "DOGE": "06-doge.jpg",
}


@dataclass
class MarketData:
    price: float
    change_24h: float
    points: list[float]
    updated_at: datetime


@dataclass
class CoinData:
    rank: int
    symbol: str
    name: str
    price: float
    change_24h: float
    points: list[float]


def load_config(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def apply_config(args: argparse.Namespace) -> argparse.Namespace:
    config_path = Path(args.config)
    config = load_config(config_path)
    defaults = {
        "device": DEFAULT_DEVICE,
        "currency": "usd",
        "output_dir": "cards",
        "mode": "album",
        "limit": 10,
        "interval": 300,
        "coin_seconds": 10,
        "album_seconds": 5,
        "coins": ",".join(DEFAULT_COIN_IDS),
    }

    mapping = {
        "device": "device_url",
        "currency": "currency",
        "output_dir": "output_dir",
        "mode": "mode",
        "limit": "limit",
        "interval": "refresh_seconds",
        "coin_seconds": "coin_seconds",
        "album_seconds": "album_seconds",
        "coins": "coins",
    }

    for arg_name, config_name in mapping.items():
        current = getattr(args, arg_name)
        if current == defaults[arg_name] and config_name in config:
            value = config[config_name]
            if arg_name == "coins" and isinstance(value, list):
                value = ",".join(value)
            setattr(args, arg_name, value)

    return args


def selected_coin_ids(args: argparse.Namespace) -> tuple[str, ...]:
    return tuple(part.strip() for part in args.coins.split(",") if part.strip())


def http_json(url: str, timeout: int = 20) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "btc-screen/1.0",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_top_coins(currency: str = "usd", limit: int = 10) -> tuple[list[CoinData], datetime]:
    params = urllib.parse.urlencode(
        {
            "vs_currency": currency,
            "order": "market_cap_desc",
            "per_page": str(limit),
            "page": "1",
            "sparkline": "true",
            "price_change_percentage": "24h",
        }
    )
    payload = http_json(f"{COINGECKO_BASE}/coins/markets?{params}")
    coins: list[CoinData] = []
    for item in payload[:limit]:
        sparkline = item.get("sparkline_in_7d", {}).get("price", [])
        points = [float(value) for value in sparkline if value is not None]
        if len(points) < 2:
            current = float(item.get("current_price") or 0)
            points = [current, current]
        coins.append(
            CoinData(
                rank=int(item.get("market_cap_rank") or len(coins) + 1),
                symbol=str(item.get("symbol") or "?").upper(),
                name=str(item.get("name") or ""),
                price=float(item.get("current_price") or 0),
                change_24h=float(item.get("price_change_percentage_24h_in_currency") or 0),
                points=points,
            )
        )
    if not coins:
        raise KeyError("CoinGecko returned no market rows")
    return coins, datetime.now()


def fetch_selected_coins(currency: str = "usd", coin_ids: tuple[str, ...] = DEFAULT_COIN_IDS) -> tuple[list[CoinData], datetime]:
    params = urllib.parse.urlencode(
        {
            "vs_currency": currency,
            "ids": ",".join(coin_ids),
            "order": "market_cap_desc",
            "sparkline": "true",
            "price_change_percentage": "24h",
        }
    )
    payload = http_json(f"{COINGECKO_BASE}/coins/markets?{params}")
    by_id = {str(item.get("id")): item for item in payload}
    coins: list[CoinData] = []
    for coin_id in coin_ids:
        item = by_id.get(coin_id)
        if not item:
            continue
        sparkline = item.get("sparkline_in_7d", {}).get("price", [])
        points = [float(value) for value in sparkline if value is not None]
        if len(points) < 2:
            current = float(item.get("current_price") or 0)
            points = [current, current]
        coins.append(
            CoinData(
                rank=int(item.get("market_cap_rank") or len(coins) + 1),
                symbol=str(item.get("symbol") or "?").upper(),
                name=str(item.get("name") or ""),
                price=float(item.get("current_price") or 0),
                change_24h=float(item.get("price_change_percentage_24h_in_currency") or 0),
                points=points,
            )
        )
    if not coins:
        raise KeyError("CoinGecko returned no selected coins")
    return coins, datetime.now()


def fetch_market_data(currency: str = "usd") -> MarketData:
    simple_params = urllib.parse.urlencode(
        {
            "ids": "bitcoin",
            "vs_currencies": currency,
            "include_24hr_change": "true",
        }
    )
    chart_params = urllib.parse.urlencode(
        {
            "vs_currency": currency,
            "days": "1",
        }
    )
    simple = http_json(f"{COINGECKO_BASE}/simple/price?{simple_params}")
    chart = http_json(f"{COINGECKO_BASE}/coins/bitcoin/market_chart?{chart_params}")

    btc = simple["bitcoin"]
    price = float(btc[currency])
    change_24h = float(btc.get(f"{currency}_24h_change", 0.0))
    points = [float(item[1]) for item in chart.get("prices", []) if len(item) >= 2]
    if len(points) < 2:
        points = [price, price]

    return MarketData(
        price=price,
        change_24h=change_24h,
        points=points,
        updated_at=datetime.now(),
    )


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / ("arialbd.ttf" if bold else "arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def money(value: float, currency: str) -> str:
    symbols = {"usd": "$", "eur": "EUR ", "rub": "RUB "}
    prefix = symbols.get(currency.lower(), currency.upper() + " ")
    if currency.lower() == "usd":
        return f"{prefix}{value:,.0f}"
    return f"{prefix}{value:,.0f}"


def compact_money(value: float, currency: str) -> str:
    symbols = {"usd": "$", "eur": "E", "rub": "R"}
    prefix = symbols.get(currency.lower(), currency.upper()[0])
    abs_value = abs(value)
    if abs_value >= 1_000:
        return f"{prefix}{value / 1000:.1f}K"
    if abs_value >= 100:
        return f"{prefix}{value:.0f}"
    if abs_value >= 1:
        return f"{prefix}{value:.2f}"
    return f"{prefix}{value:.4f}"


def draw_center(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, fill: str, font_obj) -> None:
    box = draw.textbbox((0, 0), text, font=font_obj)
    width = box[2] - box[0]
    draw.text((xy[0] - width // 2, xy[1]), text, fill=fill, font=font_obj)


def scaled_points(values: list[float], left: int, top: int, right: int, bottom: int) -> list[tuple[int, int]]:
    if not values:
        return []
    sample_count = min(72, len(values))
    if len(values) > sample_count:
        step = len(values) / sample_count
        values = [values[min(int(i * step), len(values) - 1)] for i in range(sample_count)]

    low = min(values)
    high = max(values)
    span = max(high - low, 1.0)
    width = max(right - left, 1)
    height = max(bottom - top, 1)

    points: list[tuple[int, int]] = []
    for index, value in enumerate(values):
        x = left + round(index * width / max(len(values) - 1, 1))
        y = bottom - round((value - low) * height / span)
        points.append((x, y))
    return points


def render_top10_card(coins: list[CoinData], updated_at: datetime, output: Path, currency: str = "usd") -> None:
    image = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), "#071014")
    draw = ImageDraw.Draw(image)

    title_font = font(19, bold=True)
    row_font = font(11, bold=True)
    small_font = font(9)
    tiny_font = font(8)
    dim = "#7d99a3"
    white = "#eef8fa"
    green = "#16d17f"
    red = "#ff5964"
    panel = "#0a171d"
    line = "#17323d"

    draw.rounded_rectangle((4, 4, 235, 235), radius=8, fill="#08151a", outline=line, width=2)
    draw.text((12, 10), "TOP 10 CRYPTO", fill=white, font=title_font)
    draw.text((157, 14), updated_at.strftime("%H:%M"), fill=dim, font=small_font)
    draw.text((196, 14), "7D", fill=dim, font=small_font)
    draw.line((12, 34, 228, 34), fill=line, width=1)

    row_top = 38
    row_height = 18
    for index, coin in enumerate(coins[:10]):
        y = row_top + index * row_height
        if index % 2 == 0:
            draw.rounded_rectangle((9, y - 1, 231, y + row_height - 2), radius=3, fill=panel)

        accent = green if coin.change_24h >= 0 else red
        draw.text((13, y + 2), f"{coin.rank:>2}", fill=dim, font=tiny_font)
        draw.text((31, y + 1), coin.symbol[:5], fill=white, font=row_font)
        draw.text((72, y + 2), compact_money(coin.price, currency), fill="#cfe6eb", font=small_font)
        draw.text((118, y + 2), f"{coin.change_24h:+.1f}%", fill=accent, font=small_font)

        spark_points = scaled_points(coin.points, 168, y + 3, 225, y + 14)
        if len(spark_points) >= 2:
            draw.line(spark_points, fill=accent, width=2)

    draw.line((12, 221, 228, 221), fill=line, width=1)
    draw.text((12, 224), "Market cap rank", fill=dim, font=tiny_font)
    draw.text((151, 224), "CoinGecko", fill=dim, font=tiny_font)

    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="JPEG", quality=76, optimize=True)


def render_coin_card(coin: CoinData, updated_at: datetime, output: Path, currency: str = "usd") -> None:
    image = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), "#071014")
    draw = ImageDraw.Draw(image)

    title_font = font(25, bold=True)
    price_font = font(36, bold=True)
    meta_font = font(18, bold=True)
    small_font = font(13)
    tiny_font = font(11)

    positive = coin.change_24h >= 0
    accent = "#16d17f" if positive else "#ff5964"
    dim = "#75909a"
    white = "#eef8fa"

    draw.rounded_rectangle((6, 6, 233, 233), radius=10, fill="#0b1920", outline="#15323d", width=2)
    draw.rounded_rectangle((15, 116, 225, 207), radius=8, fill="#071418", outline="#17323a", width=1)

    draw.text((18, 16), f"{coin.symbol} / {currency.upper()}", fill=white, font=title_font)
    draw.text((18, 48), coin.name[:18], fill=dim, font=small_font)
    draw.text((181, 49), f"#{coin.rank}", fill=dim, font=small_font)

    price_text = money(coin.price, currency) if coin.price >= 100 else compact_money(coin.price, currency)
    draw_center(draw, (IMAGE_SIZE // 2, 69), price_text, white, price_font)

    change_text = f"{coin.change_24h:+.2f}% 24h"
    draw_center(draw, (IMAGE_SIZE // 2, 105), change_text, accent, meta_font)

    line_points = scaled_points(coin.points, 25, 132, 215, 191)
    if len(line_points) >= 2:
        fill_points = [(line_points[0][0], 199), *line_points, (line_points[-1][0], 199)]
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.polygon(fill_points, fill=(*hex_to_rgb(accent), 34))
        image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(image)
        draw.line(line_points, fill=accent, width=3, joint="curve")

    low = min(coin.points) if coin.points else coin.price
    high = max(coin.points) if coin.points else coin.price
    draw.text((18, 213), updated_at.strftime("%H:%M"), fill=dim, font=small_font)
    draw.text((75, 215), "7D", fill=dim, font=tiny_font)
    draw.text((111, 213), f"L {compact_money(low, currency)}", fill=dim, font=tiny_font)
    draw.text((169, 213), f"H {compact_money(high, currency)}", fill=dim, font=tiny_font)

    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="JPEG", quality=80, optimize=True)


def render_card(data: MarketData, output: Path, currency: str = "usd") -> None:
    image = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), "#071014")
    draw = ImageDraw.Draw(image)

    title_font = font(23, bold=True)
    price_font = font(37, bold=True)
    meta_font = font(18, bold=True)
    small_font = font(13)

    positive = data.change_24h >= 0
    accent = "#16d17f" if positive else "#ff5964"
    dim = "#75909a"
    white = "#eef8fa"

    # Subtle layered panels keep contrast high on the physical LCD.
    draw.rounded_rectangle((6, 6, 233, 233), radius=10, fill="#0b1920", outline="#15323d", width=2)
    draw.rounded_rectangle((15, 116, 225, 208), radius=8, fill="#071418", outline="#17323a", width=1)

    draw.text((18, 17), "BTC / USD", fill=white, font=title_font)
    draw.text((18, 47), "Bitcoin", fill=dim, font=small_font)

    price_text = money(data.price, currency)
    draw_center(draw, (IMAGE_SIZE // 2, 68), price_text, white, price_font)

    change_text = f"{data.change_24h:+.2f}% 24h"
    draw_center(draw, (IMAGE_SIZE // 2, 105), change_text, accent, meta_font)

    line_points = scaled_points(data.points, 25, 131, 215, 192)
    if len(line_points) >= 2:
        fill_points = [(line_points[0][0], 199), *line_points, (line_points[-1][0], 199)]
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.polygon(fill_points, fill=(*hex_to_rgb(accent), 32))
        image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(image)
        draw.line(line_points, fill=accent, width=3, joint="curve")
        for point in line_points[:: max(1, math.floor(len(line_points) / 10))]:
            draw.ellipse((point[0] - 1, point[1] - 1, point[0] + 1, point[1] + 1), fill="#d7fff0" if positive else "#ffe2e5")

    draw.text((18, 214), data.updated_at.strftime("%H:%M"), fill=dim, font=small_font)
    draw.text((143, 214), "CoinGecko", fill=dim, font=small_font)

    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="JPEG", quality=82, optimize=True)


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def upload_file(device: str, path: Path, remote_dir: str = "/image/") -> str:
    if not device:
        raise ValueError("Device URL is not set. Pass --device or create config.json from config.example.json.")
    boundary = "----btc-screen-boundary"
    file_name = path.name
    content_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
    file_bytes = path.read_bytes()

    body = BytesIO()
    body.write(f"--{boundary}\r\n".encode("ascii"))
    body.write(
        (
            f'Content-Disposition: form-data; name="file"; filename="{file_name}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("ascii")
    )
    body.write(file_bytes)
    body.write(f"\r\n--{boundary}--\r\n".encode("ascii"))

    target = f"{device.rstrip('/')}/doUpload?dir={urllib.parse.quote(remote_dir, safe='/')}"
    request = urllib.request.Request(
        target,
        method="POST",
        data=body.getvalue(),
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(body.tell()),
            "User-Agent": "btc-screen/1.0",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def get_url(device: str, path: str) -> str:
    if not device:
        raise ValueError("Device URL is not set. Pass --device or create config.json from config.example.json.")
    url = f"{device.rstrip('/')}{path}"
    with urllib.request.urlopen(url, timeout=15) as response:
        return response.read().decode("utf-8", errors="replace")


def clear_remote_images(device: str) -> None:
    get_url(device, "/set?clear=image")


def set_album_autoplay(device: str, seconds: int = 5) -> None:
    params = urllib.parse.urlencode({"i_i": max(seconds, 1), "autoplay": 1})
    get_url(device, "/set?theme=3")
    time.sleep(0.5)
    get_url(device, f"/set?{params}")


def set_remote_image(device: str, remote_path: str, switch_theme: bool = False) -> None:
    encoded = urllib.parse.quote(remote_path, safe="/")
    urls = [f"{device.rstrip('/')}/set?img={encoded}"]
    if switch_theme:
        urls.append(f"{device.rstrip('/')}/set?theme=3")
    for url in urls:
        with urllib.request.urlopen(url, timeout=10) as response:
            response.read()


def render_album(args: argparse.Namespace) -> list[Path]:
    output_dir = Path(args.output_dir)
    coins, updated_at = fetch_selected_coins(args.currency, selected_coin_ids(args))
    rendered: list[Path] = []
    for coin in coins:
        filename = CARD_FILENAMES.get(coin.symbol, f"{coin.symbol.lower()}.jpg")
        output = output_dir / filename
        render_coin_card(coin, updated_at, output, args.currency)
        rendered.append(output)
    return rendered


def run_album(args: argparse.Namespace) -> None:
    rendered = render_album(args)
    print("Rendered album: " + ", ".join(path.name for path in rendered))
    if args.no_upload:
        return
    if args.clear_remote:
        clear_remote_images(args.device)
        time.sleep(1)
    for path in rendered:
        upload_file(args.device, path)
        print(f"Uploaded /image/{path.name}")
    set_remote_image(args.device, f"/image/{rendered[0].name}", switch_theme=False)
    set_album_autoplay(args.device, args.album_seconds)
    print(f"Album autoplay enabled every {args.album_seconds}s")


def run_once(args: argparse.Namespace) -> None:
    output = Path(args.output)
    if args.mode == "album":
        run_album(args)
        return
    if args.mode == "btc":
        data = fetch_market_data(args.currency)
        render_card(data, output, args.currency)
    elif args.mode == "top10":
        coins, updated_at = fetch_top_coins(args.currency, args.limit)
        render_top10_card(coins, updated_at, output, args.currency)
    else:
        coins, updated_at = fetch_selected_coins(args.currency, selected_coin_ids(args))
        render_coin_card(coins[0], updated_at, output, args.currency)
    print(f"Rendered {output} ({output.stat().st_size // 1024} KB)")

    if args.no_upload:
        return

    upload_file(args.device, output)
    remote_path = f"/image/{output.name}"
    set_remote_image(args.device, remote_path, switch_theme=args.switch_theme)
    print(f"Uploaded {remote_path} to {args.device}")


def run_rotation(args: argparse.Namespace) -> None:
    output = Path(args.output)
    while True:
        coins, updated_at = fetch_selected_coins(args.currency, selected_coin_ids(args))
        refresh_started = time.monotonic()
        while True:
            for coin in coins:
                render_coin_card(coin, updated_at, output, args.currency)
                print(f"Rendered {coin.symbol} ({output.stat().st_size // 1024} KB)")
                if not args.no_upload:
                    upload_file(args.device, output)
                    remote_path = f"/image/{output.name}"
                    set_remote_image(args.device, remote_path, switch_theme=args.switch_theme)
                    print(f"Uploaded {coin.symbol} to {args.device}")
                time.sleep(max(args.coin_seconds, 5))
                if args.once:
                    return
                if time.monotonic() - refresh_started >= max(args.interval, args.coin_seconds):
                    break
            if args.once or time.monotonic() - refresh_started >= max(args.interval, args.coin_seconds):
                break


def main() -> int:
    parser = argparse.ArgumentParser(description="Crypto market card for GeekMagic SmallTV Ultra.")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="Optional JSON config file.")
    parser.add_argument("--device", default=DEFAULT_DEVICE, help="Device base URL.")
    parser.add_argument("--currency", default="usd", choices=["usd", "eur", "rub"], help="Quote currency.")
    parser.add_argument("--output", default="btc.jpg", help="Local image file to render and upload.")
    parser.add_argument("--output-dir", default="cards", help="Local directory for album card files.")
    parser.add_argument("--mode", choices=["album", "rotate", "top10", "btc"], default="album", help="Card layout.")
    parser.add_argument("--coins", default=",".join(DEFAULT_COIN_IDS), help="Comma-separated CoinGecko coin ids for album/rotate mode.")
    parser.add_argument("--limit", type=int, default=10, help="Number of top market-cap coins in top10 mode.")
    parser.add_argument("--interval", type=int, default=300, help="Refresh interval in seconds.")
    parser.add_argument("--coin-seconds", type=int, default=10, help="Seconds to show each selected coin in rotate mode.")
    parser.add_argument("--album-seconds", type=int, default=5, help="Device album autoplay interval in seconds.")
    parser.add_argument("--clear-remote", action="store_true", help="Delete all current device album images before upload.")
    parser.add_argument("--once", action="store_true", help="Run one update and exit.")
    parser.add_argument("--no-upload", action="store_true", help="Render locally without uploading.")
    parser.add_argument("--switch-theme", action="store_true", help="Switch the device to Photo Album after upload.")
    args = apply_config(parser.parse_args())

    if args.mode == "rotate" and not args.once:
        while True:
            try:
                run_rotation(args)
            except (urllib.error.URLError, TimeoutError, KeyError, OSError, ValueError) as exc:
                print(f"Update failed: {exc}")
                time.sleep(30)

    while True:
        try:
            if args.mode == "rotate":
                run_rotation(args)
            else:
                run_once(args)
        except (urllib.error.URLError, TimeoutError, KeyError, OSError, ValueError) as exc:
            print(f"Update failed: {exc}")
        if args.once:
            return 0
        time.sleep(max(args.interval, 30))


if __name__ == "__main__":
    raise SystemExit(main())
