"""Live desk settings, from environment variables or a KEY=VALUE file (deploy/live_desk.env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = {"KITE_API_KEY": "kite_api_key", "KITE_API_SECRET": "kite_api_secret",
            "TELEGRAM_BOT_TOKEN": "bot_token", "LIVE_DESK_CHAT_ID": "chat_id", "LIVE_DESK_OWNER_ID": "owner_id"}


@dataclass(frozen=True)
class Config:
    kite_api_key: str
    kite_api_secret: str
    bot_token: str
    chat_id: str                      # where messages go: your private chat with the bot
    owner_id: str                     # the only Telegram user whose commands are obeyed
    repo_dir: Path = ROOT
    gap_alert_pct: float = 3.0        # pre-open gap that is flagged
    move_levels_pct: tuple = (5.0, 8.0, 12.0)   # an intraday move past each level is reported once a day
    poll_seconds: int = 60
    refresh_time: str = "08:20"       # IST: pull the repository for last night's ledgers
    login_time: str = "08:30"
    preopen_time: str = "09:13"       # after NSE's pre-open order matching
    pnl_times: tuple = ("11:30", "14:00")
    rebalance_time: str = "14:45"
    close_time: str = "15:35"
    gh_token: str = ""                # optional fine-grained token (this repository, Actions: read and write only)
    gh_repo: str = "shubhamkrpal3-web/v5-stockpicker"
    dispatches: tuple = (("daily_refresh.yml", "mon-fri", "20:00"), ("weekly_signal.yml", "mon", "08:50"))
    state_dir: Path = Path.home() / ".v5_live_desk"

    def describe(self) -> str:
        """The settings without secrets."""
        return (f"repo {self.repo_dir}\nchat {self.chat_id}, owner {self.owner_id}\n"
                f"gap alert {self.gap_alert_pct}%, move levels {self.move_levels_pct}, poll every {self.poll_seconds}s\n"
                f"times (IST): refresh {self.refresh_time}, login {self.login_time}, pre-open {self.preopen_time}, "
                f"P&L {', '.join(self.pnl_times)}, rebalance list {self.rebalance_time}, close {self.close_time}\n"
                f"GitHub starts: {'on' if self.gh_token else 'off (no GH_DISPATCH_TOKEN)'} "
                f"{', '.join(f'{w} {d} {t}' for w, d, t in self.dispatches)}")


def read_env_file(path) -> dict:
    out = {}
    p = Path(path).expanduser()
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def load(env: dict | None = None, env_file=None) -> Config:
    vals = read_env_file(env_file) if env_file else {}
    vals.update({k: v for k, v in (os.environ if env is None else env).items() if v})
    missing = [k for k in REQUIRED if not vals.get(k)]
    if missing:
        raise SystemExit(f"live desk: missing settings {', '.join(missing)} (see deploy/live_desk.env.example)")
    kw = {attr: vals[key].strip() for key, attr in REQUIRED.items()}
    if vals.get("LIVE_DESK_REPO_DIR"):
        kw["repo_dir"] = Path(vals["LIVE_DESK_REPO_DIR"]).expanduser()
    if vals.get("LIVE_DESK_STATE_DIR"):
        kw["state_dir"] = Path(vals["LIVE_DESK_STATE_DIR"]).expanduser()
    if vals.get("LIVE_DESK_GAP_PCT"):
        kw["gap_alert_pct"] = float(vals["LIVE_DESK_GAP_PCT"])
    if vals.get("LIVE_DESK_MOVE_LEVELS"):
        kw["move_levels_pct"] = tuple(float(x) for x in vals["LIVE_DESK_MOVE_LEVELS"].split(","))
    if vals.get("LIVE_DESK_POLL_SECONDS"):
        kw["poll_seconds"] = max(15, int(vals["LIVE_DESK_POLL_SECONDS"]))
    if vals.get("LIVE_DESK_PNL_TIMES"):
        kw["pnl_times"] = tuple(x.strip() for x in vals["LIVE_DESK_PNL_TIMES"].split(",") if x.strip())
    if vals.get("GH_DISPATCH_TOKEN"):
        kw["gh_token"] = vals["GH_DISPATCH_TOKEN"].strip()
    if vals.get("GH_REPO"):
        kw["gh_repo"] = vals["GH_REPO"].strip()
    if vals.get("LIVE_DESK_DISPATCHES"):              # workflow@days@HH:MM;...  days: mon-fri, mon, sat, daily
        kw["dispatches"] = tuple(tuple(x.split("@")) for x in vals["LIVE_DESK_DISPATCHES"].split(";") if x.count("@") == 2)
    return Config(**kw)
