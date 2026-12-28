"""Tokens each profile spent on a subscription, from the sessions Hermes already keeps. Read only."""
from __future__ import annotations

import contextlib
import sqlite3
import time

from . import store


def by_profile(provider: str, days: int = 7) -> list[dict]:
    since, out = time.time() - days * 86400, []
    for name, home in store.profiles():
        db = home / "state.db"
        if not db.is_file():
            continue
        with contextlib.suppress(sqlite3.Error), contextlib.closing(
                sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=2)) as c:
            tokens, sessions = c.execute(
                "SELECT COALESCE(SUM(COALESCE(input_tokens,0)+COALESCE(output_tokens,0)+COALESCE(cache_read_tokens,0)"
                "+COALESCE(cache_write_tokens,0)),0), COUNT(*) FROM sessions WHERE billing_provider=? AND started_at>?",
                (provider, since)).fetchone()
            if tokens:
                out.append({"profile": name, "tokens": tokens, "sessions": sessions})
    return sorted(out, key=lambda x: -x["tokens"])
