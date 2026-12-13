"""
email_sender.py
===============
Sends an email with an Excel attachment via Gmail SMTP.

Requires env vars:
  EMAIL_FROM            - your gmail address (e.g. shubhamkrpal3@gmail.com)
  EMAIL_TO              - recipient (usually same as FROM for daily reports)
  GMAIL_APP_PASSWORD    - 16-char Google app password (NOT your gmail login password)

How to get a Gmail app password:
  1. https://myaccount.google.com/security
  2. Turn ON 2-Step Verification (if not already on)
  3. Go to https://myaccount.google.com/apppasswords
  4. Pick "Mail" / "Other (Custom name)" -> "V5 stockpicker"
  5. Google shows a 16-char password - copy it (only shown once)
  6. Save to GitHub Secrets as GMAIL_APP_PASSWORD

Usage:
  python email_sender.py --subject "V5 Daily Report 2026-06-10" \
                        --body "See attached" \
                        --attach data/reports/V5_Daily_Report_2026-06-10.xlsx

  # Or read the body text from a file (e.g. a generated daily summary):
  python email_sender.py --subject "V5 Daily Report" \
                        --body-file /tmp/email_body.txt \
                        --attach V5_Live_Tracker.xlsx
"""
from __future__ import annotations

import argparse
import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path


def send_email(subject: str, body: str, attachment_path: str | None = None,
               from_addr: str | None = None, to_addr: str | None = None) -> None:
    from_addr = (from_addr or os.environ.get("EMAIL_FROM") or "").strip()
    to_addr = (to_addr or os.environ.get("EMAIL_TO") or "").strip()
    # Google shows an app password as 'abcd efgh ijkl mnop'. The spaces (or a line break pasted with it into the
    # secret) are not part of it, and Gmail rejects the login if they are sent.
    password = "".join((os.environ.get("GMAIL_APP_PASSWORD") or "").split())
    if not from_addr or not to_addr or not password:
        raise RuntimeError(
            "Missing EMAIL_FROM / EMAIL_TO / GMAIL_APP_PASSWORD env vars."
        )

    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    if attachment_path:
        p = Path(attachment_path)
        if not p.exists():
            raise FileNotFoundError(f"Attachment not found: {p}")
        with open(p, "rb") as f:
            data = f.read()
        msg.add_attachment(
            data,
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=p.name,
        )

    context = ssl.create_default_context()
    # timeout: a stalled connection fails in a minute instead of holding the runner
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=60) as server:
        try:
            server.login(from_addr, password)
        except (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected) as e:
            # 2026-11-16 onwards: Gmail closed the connection at AUTH on every run. Closing the connection is how
            # Gmail answers a wrong address/app-password pair (checked 2026-12-05 with a deliberately false login).
            shape = ("16 letters" if len(password) == 16 and password.isalpha()
                     else f"{len(password)} characters, not the 16 letters of an app password")
            raise SystemExit(
                f"[ERROR] Gmail refused the login for {from_addr} ({type(e).__name__}: {e}): it does not accept this "
                f"address with this app password (GMAIL_APP_PASSWORD holds {shape}, spaces removed). The app "
                "password must be created on the same Google account as EMAIL_FROM, with 2-Step Verification on, "
                "and is revoked when that account's password changes. Check the pair with v5_modules/check_gmail_login.py, "
                "then update the repository secret (Settings > Secrets and variables > Actions).") from e
        server.send_message(msg)
    print(f"[INFO] Email sent to {to_addr} (subject: {subject})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True)
    ap.add_argument("--body", default="See attached.")
    ap.add_argument("--body-file", default=None, help="Read body text from this file; takes precedence over --body when present and non-empty.")
    ap.add_argument("--attach", default=None)
    ap.add_argument("--from-addr", default=None)
    ap.add_argument("--to-addr", default=None)
    ap.add_argument("--once-per-session", default=None, metavar="EQUITY_LOG",
                    help="send only if the ledger's latest session (last DATE in this equity log) was not emailed "
                         "before; the session sent is recorded in last_email_session.txt next to the log")
    args = ap.parse_args()

    session, marker = None, None
    if args.once_per_session:
        session, marker = latest_session(args.once_per_session)
        if session and marker.exists() and marker.read_text(encoding="utf-8").strip() == session:
            print(f"[INFO] the report for ledger session {session} was emailed already; nothing sent")
            return

    body = args.body
    if args.body_file:
        p = Path(args.body_file)
        if p.exists() and p.stat().st_size > 0:
            body = p.read_text(encoding="utf-8")
        else:
            print(f"[WARN] --body-file {p} missing or empty; falling back to --body")

    send_email(args.subject, body, args.attach, args.from_addr, args.to_addr)
    if session and marker:
        marker.write_text(session + "\n", encoding="utf-8")


def latest_session(equity_log: str) -> tuple[str | None, Path]:
    """(the ledger's latest session date, the marker file recording the last session emailed)."""
    p = Path(equity_log)
    marker = p.parent / "last_email_session.txt"
    if not p.exists():
        return None, marker
    lines = [ln for ln in p.read_text(encoding="utf-8").splitlines()[1:] if ln.strip()]
    return (lines[-1].split(",", 1)[0].strip() if lines else None), marker


if __name__ == "__main__":
    main()
