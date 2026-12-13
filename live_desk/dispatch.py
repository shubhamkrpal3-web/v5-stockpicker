"""Start GitHub workflows on time (GitHub's own schedule started the nightly job 2-22 hours late in Nov-Dec 2026).

A manual start ("workflow_dispatch") begins within seconds. The token needs only this repository and the
"Actions: read and write" permission: it can start and cancel workflow runs, not read secrets or change code.
GitHub's schedules stay in place as a backup; the workflows skip work and messages that were already done.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import requests

DAYS = {"daily": range(7), "mon-fri": range(5), "mon": (0,), "tue": (1,), "wed": (2,), "thu": (3,), "fri": (4,),
        "sat": (5,), "sun": (6,)}
WINDOW = timedelta(hours=3)            # a desk restarted late still starts a job up to 3 hours after its time


def due(entries, now: datetime, done: set) -> list[str]:
    out = []
    for wf, days, hhmm in entries:
        if now.weekday() not in DAYS.get(days, ()):
            continue
        h, m = (int(x) for x in hhmm.split(":"))
        start = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if start <= now <= start + WINDOW and (wf, now.date()) not in done:
            out.append(wf)
    return out


def start_workflow(repo: str, workflow: str, token: str, ref: str = "main", http=None) -> tuple[bool, str]:
    http = http or requests
    try:
        r = http.post(f"https://api.github.com/repos/{repo}/actions/workflows/{workflow}/dispatches",
                      json={"ref": ref}, timeout=20,
                      headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                               "X-GitHub-Api-Version": "2022-11-28"})
    except requests.RequestException as e:
        return False, f"{type(e).__name__}: {e}"
    if r.status_code == 204:
        return True, "started"
    return False, f"HTTP {r.status_code}: {r.text[:200]}"
