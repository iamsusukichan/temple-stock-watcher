# Temple shop stock watcher → Telegram

Watches these 4 products and sends you a Telegram message when any comes back in stock:

| ID | Product |
|----|---------|
| 470 | Offer God 許願卡 ($18) |
| 475 | Profit God 許願卡 ($18) |
| 486 | Offer God 許願卡 2.0 ($88) |
| 487 | Profit God 許願卡 2.0 ($88) |

How it works: each product page shows `庫存：N` (stock). The bot reads N. When it changes from 0 to more than 0, you get one message with the link.

---

## Step 1: Make a Telegram bot (2 minutes)

1. In Telegram, open **@BotFather** → send `/newbot` → pick a name → copy the **token** (looks like `123456789:AAH...`).
2. Open your new bot and press **Start** (or send it any message).
3. In a browser, open `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
   and find `"chat":{"id":123456789` → that number is your **chat id**.

## Step 2: Choose where it runs

### Option A: GitHub Actions (free, runs 24/7, no computer needed). Recommended.

1. Use a **public** repo. Public repos get unlimited free Actions minutes. Private repos get 2,000 minutes a month, which a 5-minute check uses up in about a week. Your token and chat id stay private in encrypted Secrets.
2. Repo → **Settings → Secrets and variables → Actions → New repository secret**:
   - `TELEGRAM_BOT_TOKEN` = your token
   - `TELEGRAM_CHAT_ID` = your chat id
3. Repo → **Actions** tab → open "Stock watcher" → **Run workflow** with **"Send a Telegram test message"** ticked. You should get a message within a minute.

It then checks about every 5 minutes. GitHub sometimes delays scheduled runs by 5 to 15 minutes. GitHub also turns off schedules after 60 days with no repo activity, so the workflow makes an empty commit every 30 days to keep it running.

### Option B: Your own computer / Raspberry Pi / VPS (checks exactly every N minutes)

Needs Python 3.8+. No extra packages.

**Mac / Linux**
```bash
export TELEGRAM_BOT_TOKEN="123456789:AAH..."
export TELEGRAM_CHAT_ID="123456789"
python3 stock_watcher.py --test    # should send you a test message
python3 stock_watcher.py           # runs forever, checks every 5 min
```

**Windows (PowerShell)**
```powershell
$env:TELEGRAM_BOT_TOKEN="123456789:AAH..."
$env:TELEGRAM_CHAT_ID="123456789"
python stock_watcher.py --test
python stock_watcher.py
```

Change the interval with `CHECK_INTERVAL` (seconds), e.g. `CHECK_INTERVAL=120`.
Please don't go much below 1 to 2 minutes. It's a small charity site.

---

## Sharing with friends
- **Group (easiest):** make a Telegram group with your friends, add your bot to it, send a message in the group, then open `getUpdates` again. The group's chat id is a negative number like `-1001234567890`. Use that as `TELEGRAM_CHAT_ID`.
- **Each person privately:** each friend opens your bot and presses Start. Get their ids from `getUpdates`, then list them all separated by commas: `TELEGRAM_CHAT_ID=111111111,222222222`

## Adding or removing products
Edit the `PRODUCTS` list at the top of `stock_watcher.py`. The ID is the number in the product URL (`/product/486`).

## Messages you'll get
- `✅ BACK IN STOCK! ...` once when an item becomes available
- `❌ Sold out again: ...` if it goes back to 0
