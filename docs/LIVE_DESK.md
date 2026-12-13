# Live desk

Market-hours monitoring for the two V5 paper accounts (the weekly swing ledger and the monthly account), with live
Zerodha prices and Telegram messages. It is phase 1 of the live trading desk: it watches and reports. It never
places, changes or cancels an order. Its Zerodha client only knows two endpoints, the daily login and quotes
(`live_desk/kite.py`), and a test fails if anything else is added.

## What you receive (times IST, trading days)

| When | Message |
|---|---|
| 08:30 | Login link, if you have not logged in to Zerodha today (again every 30 minutes until you do) |
| 09:13 | Pre-open: every holding's opening price against yesterday's close, gaps of 3% or more first; on Mondays also the swing ledger's buys at the open, with share counts |
| 09:15-15:30 | Alerts, each sent once a day: a holding past ±5%, ±8%, ±12% on the day; a swing holding touching its stop; a holding at its upper or lower circuit |
| 11:30, 14:00 | Profit and loss of both accounts at live prices, with the best and worst movers |
| 14:45 | On a monthly rebalance day (the first session of a month): the exact sells and buys, with share counts at live prices. The paper account trades at that day's close |
| 15:35 | Close summary |
| Month-end night | From the nightly job: next month's 20 stocks, set from the month-end close (stocks in, out, kept) |

Commands (only you are obeyed; anyone else's messages are ignored): `/pnl`, `/holdings`, `/status`, `/login`,
`/token <address>`, `/help`.

The desk also starts GitHub's nightly job at 20:00 and Monday's signal at 08:50, on time (optional; see step 4).
GitHub's own schedules stay as a backup, and a second run of the same night sends no duplicate Telegram message or
email.

## Every morning: log in (about 30 seconds)

Zerodha requires a person to log in every day; the desk cannot and does not do it for you.

1. At 08:30 the desk sends a link. Open it and sign in on Zerodha's page as usual (password and 2FA).
2. Zerodha then opens `https://127.0.0.1/...`, which fails to load. That is expected.
3. Copy that page's full address and send it to the bot: `/token <address>` (or just paste the address).
4. The desk replies "Logged in to Zerodha for today". The session lasts until about 06:00 the next morning.

## One-time setup

### 1. Zerodha Kite Connect app
1. Sign in at https://developers.kite.trade and create an app (type Connect). Live quotes need the plan that
   includes market data: check the current price on that site. The free personal plan has no market data.
2. Set the app's Redirect URL to `https://127.0.0.1/`.
3. Note the API key and API secret. They go only into the server's settings file (step 3), nowhere else.

### 2. Telegram
1. Open a private chat with the V5 bot (the bot that posts the nightly reports) and send it any message.
2. On the server, after step 3's first run: `cd ~/v5-stockpicker && .venv/bin/python -m live_desk.run --whoami`
   shows your Telegram user id. Put it in both `LIVE_DESK_CHAT_ID` and `LIVE_DESK_OWNER_ID`.

Keep the desk's messages in this private chat. Sending stock signals to other people (for example in a channel
others can join) falls under SEBI's research-analyst rules.

### 3. The server (Oracle Cloud free tier, Ubuntu)
The small free AMD instance (1 GB memory) is enough for the desk.
```bash
curl -fsSLO https://raw.githubusercontent.com/shubhamkrpal3-web/v5-stockpicker/main/deploy/setup_server.sh
bash setup_server.sh          # installs, then creates ~/.v5_live_desk.env and stops
nano ~/.v5_live_desk.env      # fill in the settings (deploy/live_desk.env.example explains each)
bash setup_server.sh          # checks the settings and starts the service
journalctl -u live-desk -f    # the desk's log
```
Oracle may reclaim an idle free-tier instance; upgrading the account to Pay As You Go stops that and costs nothing
while you use only Always Free shapes (set a budget alert).

Until the server is ready, the desk can run on a Windows PC during market hours: make a separate clone of the
repository (the desk pulls it every morning), fill in `%USERPROFILE%\.v5_live_desk.env`, and run
`deploy\run_live_desk.ps1`.

### 4. Optional: start GitHub's jobs on time
GitHub started the scheduled nightly job 2-22 hours late in Nov-Dec 2026. In GitHub: Settings > Developer settings >
Fine-grained tokens > Generate: repository access "Only select repositories" (this one), permission "Actions: Read
and write", nothing else. Put it in `GH_DISPATCH_TOKEN`. That token can start and cancel workflow runs; it cannot
read secrets or change code.

## Checking it

- `python -m live_desk.run --demo` (anywhere, no settings needed): a simulated trading day on the repository's
  holdings, with random prices, printed to the screen.
- `python -m live_desk.run --check`: the settings (without secrets), the holdings it loaded, today's calendar.
- `/status` in Telegram: logged in or not, holdings, alerts today, the last price error.

## How it fits

- Holdings come from last night's ledgers in the repository (`data/live_signals/positions.csv`,
  `data/live_signals/monthly/`), pulled at 08:20. The desk writes nothing to the repository.
- The rebalance list uses the monthly account's own rebalancing function (`monthly_paper.rebalance`) at live prices,
  on the target set on the month-end night (`data/live_signals/monthly/next_target.csv`), so it shows the same
  trades the paper account makes at the close, except for price changes after 14:45.
- Monday's entry list follows the swing ledger's rules (fresh signal, highest confidence first, free slots, whole
  shares from the signal close). The ledger fills at the actual open.
- Settings: `live_desk/config.py`; tests: `tests/test_live_desk.py`.
