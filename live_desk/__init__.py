"""Live desk: market-hours monitoring for the V5 paper accounts (docs/LIVE_DESK.md).

It watches the holdings of the swing ledger and the monthly account with live Zerodha (Kite Connect) prices and
sends Telegram messages: a login link before the open, the pre-open gap report and Monday's entry list, alerts for
large moves, stops and circuit limits, profit-and-loss snapshots, the rebalance trade list on a monthly rebalance
day, and a close summary. It also starts the GitHub nightly jobs on time.

It never places, modifies or cancels an order: its Kite client has no such endpoint. Orders, if any, are placed by
the account holder in the broker's app.
"""
