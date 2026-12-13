"""A read-only Kite Connect (Zerodha) client: the login link, the daily session, and quotes.

It deliberately implements nothing else. There is no order, position, holdings or funds endpoint, and every
request is checked against ALLOWED_PATHS, so this desk cannot place, change or cancel an order.

The daily login stays manual, as Zerodha requires: the account holder opens login_url(), signs in with their
password and two-factor code on Zerodha's own page, and Zerodha redirects to the app's redirect URL with a
request_token. That token is exchanged here for the day's access token using the API secret, which never leaves
the server. Access tokens expire at about 06:00 IST the next morning.
"""
from __future__ import annotations

import hashlib
import re

import requests

API = "https://api.kite.trade"
LOGIN = "https://kite.zerodha.com/connect/login?v=3&api_key={}"
ALLOWED_PATHS = ("/session/token", "/quote")
MAX_PER_QUOTE = 400                     # Kite allows 500 instruments per quote call


class KiteError(RuntimeError):
    pass


class TokenExpired(KiteError):
    """No valid session: the account holder must log in again."""


def request_token_from(text: str) -> str | None:
    """The request_token in a pasted redirect URL, or a pasted bare token."""
    m = re.search(r"request_token=([A-Za-z0-9]+)", text or "")
    if m:
        return m.group(1)
    t = (text or "").strip()
    return t if re.fullmatch(r"[A-Za-z0-9]{16,64}", t) else None


def checksum(api_key: str, request_token: str, api_secret: str) -> str:
    return hashlib.sha256((api_key + request_token + api_secret).encode()).hexdigest()


class ReadOnlyKite:
    def __init__(self, api_key: str, api_secret: str, access_token: str | None = None, session=None,
                 timeout: float = 15):
        self.api_key, self._secret, self.access_token = api_key, api_secret, access_token
        self.http = session or requests.Session()
        self.timeout = timeout

    def login_url(self) -> str:
        return LOGIN.format(self.api_key)

    def create_session(self, request_token: str) -> str:
        data = self._request("POST", "/session/token", auth=False,
                             data={"api_key": self.api_key, "request_token": request_token,
                                   "checksum": checksum(self.api_key, request_token, self._secret)})
        self.access_token = data["access_token"]
        return self.access_token

    def quotes(self, symbols, exchange: str = "NSE") -> dict:
        """{symbol: {last_price, open, high, low, prev_close, upper_circuit, lower_circuit, volume, time}}."""
        out, syms = {}, sorted({s for s in symbols if s})
        for i in range(0, len(syms), MAX_PER_QUOTE):
            data = self._request("GET", "/quote", params=[("i", f"{exchange}:{s}") for s in syms[i:i + MAX_PER_QUOTE]])
            for key, q in data.items():
                ohlc = q.get("ohlc") or {}
                out[key.split(":", 1)[1]] = {
                    "last_price": _f(q.get("last_price")), "open": _f(ohlc.get("open")), "high": _f(ohlc.get("high")),
                    "low": _f(ohlc.get("low")), "prev_close": _f(ohlc.get("close")),
                    "upper_circuit": _f(q.get("upper_circuit_limit")), "lower_circuit": _f(q.get("lower_circuit_limit")),
                    "volume": q.get("volume"), "time": q.get("timestamp") or q.get("last_trade_time")}
        return out

    def _request(self, method: str, path: str, params=None, data=None, auth: bool = True):
        if path not in ALLOWED_PATHS:                                   # read-only by construction
            raise KiteError(f"path {path} is not allowed on the live desk")
        headers = {"X-Kite-Version": "3"}
        if auth:
            if not self.access_token:
                raise TokenExpired("not logged in today")
            headers["Authorization"] = f"token {self.api_key}:{self.access_token}"
        try:
            r = self.http.request(method, API + path, params=params, data=data, headers=headers, timeout=self.timeout)
        except requests.RequestException as e:
            raise KiteError(f"{type(e).__name__}: {e}") from e
        try:
            j = r.json()
        except ValueError:
            raise KiteError(f"HTTP {r.status_code} without a JSON body") from None
        if r.status_code == 403 or j.get("error_type") == "TokenException":
            self.access_token = None
            raise TokenExpired(j.get("message") or "session expired")
        if j.get("status") != "success":
            raise KiteError(j.get("message") or f"HTTP {r.status_code}")
        return j.get("data") or {}


def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None
