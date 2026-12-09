#!/usr/bin/env python3
"""
Stock watcher for temples.tungwahcsd.org (Offer God / Profit God wish cards).

Checks each product page, reads "庫存：N" (stock), and sends a Telegram message
when a product goes from out of stock to in stock.

Only uses the Python standard library - no pip install needed.

Usage:
  python stock_watcher.py --test     # send a test Telegram message and exit
  python stock_watcher.py --once     # check once (for cron / GitHub Actions)
  python stock_watcher.py            # run forever, checking every CHECK_INTERVAL seconds

Settings come from environment variables:
  TELEGRAM_BOT_TOKEN   token from @BotFather   (required)
  TELEGRAM_CHAT_ID     your chat id            (required)
  CHECK_INTERVAL       seconds between checks in loop mode (default 300 = 5 min)
  STATE_FILE           where the last-seen stock is saved (default state.json)
"""

import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime

BASE = "https://temples.tungwahcsd.org"

# The 4 products in https://temples.tungwahcsd.org/shop?tag=52
PRODUCTS = {
    470: "Offer God 許願卡 ($18)",
    475: "Profit God 許願卡 ($18)",
    486: "Offer God 許願卡 2.0 ($88)",
    487: "Profit God 許願卡 2.0 ($88)",
}

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
CHECK_INTERVAL = int(os.environ.get("CHECK_INTERVAL", "300"))
STATE_FILE = os.environ.get("STATE_FILE", "state.json")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def log(msg):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}", flush=True)


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept-Language": "zh-HK,zh;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def page_text(raw_html):
    """Turn HTML into plain text so '庫存：<span>0</span>' becomes '庫存：0'."""
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw_html)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t)


def parse_stock(raw_html):
    """Return (in_stock: bool, qty: int|None)."""
    text = page_text(raw_html)
    m = re.search(r"庫存\s*[：:]\s*(\d+)", text)
    qty = int(m.group(1)) if m else None
    has_cart_button = "加入去購物車" in text
    sold_out = "缺貨" in text
    if qty is not None:
        in_stock = qty > 0
    else:
        # Fallback if the stock number is ever hidden
        in_stock = has_cart_button and not sold_out
    return in_stock, qty


def check_product(pid):
    url = f"{BASE}/product/{pid}?_lang=zh-TW"
    return parse_stock(fetch(url))


def send_telegram(text):
    """Send to every chat id in TELEGRAM_CHAT_ID (comma-separated for several people/groups)."""
    chat_ids = [c.strip() for c in CHAT_ID.split(",") if c.strip()]
    if not TOKEN or not chat_ids:
        log("Telegram not configured (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing). Message was:\n" + text)
        return False
    any_ok = False
    for cid in chat_ids:
        data = urllib.parse.urlencode({
            "chat_id": cid,
            "text": text,
            "disable_web_page_preview": "false",
        }).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data=data)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                if json.load(r).get("ok", False):
                    any_ok = True
                else:
                    log(f"Telegram returned ok=false for chat {cid}")
        except Exception as e:
            log(f"Telegram send to chat {cid} failed: {e}")
    return any_ok


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def run_check():
    state = load_state()
    changed = False
    for pid, name in PRODUCTS.items():
        try:
            in_stock, qty = check_product(pid)
        except Exception as e:
            log(f"{name}: could not load page ({e})")
            continue

        key = str(pid)
        was_in_stock = state.get(key, {}).get("in_stock", False)
        log(f"{name}: {'IN STOCK' if in_stock else 'out of stock'} (庫存={qty})")

        if in_stock and not was_in_stock:
            url = f"{BASE}/product/{pid}"
            msg = (f"✅ BACK IN STOCK!\n{name}\n"
                   f"庫存 / stock: {qty if qty is not None else '?'}\n{url}")
            if send_telegram(msg):
                log(f"Notified: {name}")
            else:
                # don't record it as in stock, so we retry the alert next time
                continue
        elif was_in_stock and not in_stock:
            send_telegram(f"❌ Sold out again: {name}\n{BASE}/product/{pid}")

        new = {"in_stock": in_stock, "qty": qty}
        if state.get(key) != new:
            state[key] = new
            changed = True

    if changed:
        save_state(state)
    return changed


def main():
    args = sys.argv[1:]
    if "--test" in args:
        ok = send_telegram("🔔 Test from your temple shop stock watcher. Notifications are working!")
        log("Test message sent." if ok else "Test message FAILED - check token and chat id.")
        sys.exit(0 if ok else 1)

    if "--once" in args:
        run_check()
        return

    log(f"Watching {len(PRODUCTS)} products every {CHECK_INTERVAL}s. Ctrl+C to stop.")
    while True:
        try:
            run_check()
        except Exception as e:
            log(f"Unexpected error: {e}")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
