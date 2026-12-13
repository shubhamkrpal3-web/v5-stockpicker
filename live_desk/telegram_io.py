"""Telegram for the live desk: messages to the owner's private chat, and commands from the owner only."""
from __future__ import annotations

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "v5_modules"))
from telegram_broadcaster import send as _send  # noqa: E402

API = "https://api.telegram.org/bot{}/{}"


class TelegramIO:
    def __init__(self, token: str, chat_id: str, owner_id: str, http=None):
        self.token, self.chat_id, self.owner_id = token, str(chat_id), str(owner_id)
        self.http = http or requests
        self.offset = None

    def send(self, text: str) -> bool:
        resp = _send(text, token=self.token, chat_id=self.chat_id)
        if not resp.get("ok"):
            print(f"[desk] Telegram send failed: {resp}", flush=True)
        return bool(resp.get("ok"))

    def _updates(self, offset=None, timeout: int = 0) -> list:
        try:
            r = self.http.get(API.format(self.token, "getUpdates"),
                              params={"offset": offset, "timeout": timeout, "allowed_updates": '["message"]'},
                              timeout=timeout + 15)
            j = r.json()
        except (requests.RequestException, ValueError) as e:
            print(f"[desk] Telegram getUpdates failed: {e}", flush=True)
            return []
        return (j.get("result") or []) if j.get("ok") else []

    def skip_backlog(self) -> None:
        """Start after the newest message, so old commands (an old /token) are never replayed."""
        last = self._updates(offset=-1)
        if last:
            self.offset = last[-1]["update_id"] + 1

    def commands(self) -> list[tuple[str, str]]:
        """New (command, argument) pairs sent by the owner. Messages from anyone else are dropped."""
        out = []
        for u in self._updates(offset=self.offset):
            self.offset = u["update_id"] + 1
            m = u.get("message") or {}
            sender = str((m.get("from") or {}).get("id", ""))
            text = (m.get("text") or "").strip()
            if sender != self.owner_id:
                print(f"[desk] ignored a message from Telegram user {sender}", flush=True)
                continue
            if text.startswith("/"):
                cmd, _, arg = text.partition(" ")
                out.append((cmd.split("@")[0].lower(), arg.strip()))
            elif "request_token=" in text:                     # a pasted redirect URL on its own
                out.append(("/token", text))
        return out

    def senders(self) -> list[tuple[str, str, str]]:
        """(user id, name, text) of recent messages to the bot, for setting LIVE_DESK_OWNER_ID and the chat id."""
        out = []
        for u in self._updates():
            m = u.get("message") or {}
            f = m.get("from") or {}
            out.append((str(f.get("id", "")), " ".join(x for x in (f.get("first_name"), f.get("last_name")) if x),
                        f"chat {m.get('chat', {}).get('id')}: {(m.get('text') or '')[:40]}"))
        return out
