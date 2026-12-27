#!/usr/bin/env python3
"""40-Country Google Trends Breakout & Breaking-News Webhook Alerter (No pytrends 429s).

Usage:
    export APIFY_TOKEN="apify_api_..."
    export WEBHOOK_URL="https://hooks.slack.com/services/..."  # optional Slack/Discord/n8n webhook
    python client.py --geos US,GB,DE,FR,JP --min-traffic 10000 --since-hours 24 --only-new
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.request
from typing import Any

STANDBY_URL = "https://api-scope--google-trends-fast-breakouts-api.apify.actor"


def fetch_breakouts(token: str, geos: list[str], keyword: str, min_traffic: int, since_hours: int, limit: int, only_new: bool, state_key: str) -> list[dict[str, Any]]:
    payload = {
        "geos": geos,
        "keyword": keyword,
        "min_traffic": min_traffic,
        "since_hours": since_hours,
        "limit": limit,
        "mode": "trending_now",
        "only_new": only_new,
        "state_key": state_key,
    }
    req = urllib.request.Request(
        STANDBY_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8")).get("items") or []


def send_webhook(url: str, trends: list[dict[str, Any]]) -> None:
    lines = []
    for t in trends[:15]:
        news = (t.get("newsItems") or [{}])[0]
        hl = f" — {news.get('title', '')}" if news.get("title") else ""
        lines.append(f"[{t.get('geo','?')}] {t.get('title','')} ({t.get('approxTrafficRaw','')}){hl}")
    body = {"text": "Breakout Google Trends:\n" + "\n".join(lines), "items": trends[:25]}
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()


def main() -> None:
    ap = argparse.ArgumentParser(description="Poll hourly 40-country breakout trends with breaking-news context.")
    ap.add_argument("--geos", default="US,GB,DE,JP", help="Comma-separated ISO-2 codes (40 supported)")
    ap.add_argument("--keyword", default="")
    ap.add_argument("--min-traffic", type=int, default=10000)
    ap.add_argument("--since-hours", type=int, default=24)
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--only-new", action="store_true")
    ap.add_argument("--state-key", default="newsroom_trends")
    args = ap.parse_args()

    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        raise SystemExit("Set APIFY_TOKEN first (free trial: https://apify.com/api_scope/google-trends-fast-breakouts-api)")

    items = fetch_breakouts(
        token=token,
        geos=[g.strip().upper() for g in args.geos.split(",") if g.strip()],
        keyword=args.keyword,
        min_traffic=args.min_traffic,
        since_hours=args.since_hours,
        limit=args.limit,
        only_new=args.only_new,
        state_key=args.state_key,
    )
    for t in items:
        news = (t.get("newsItems") or [{}])[0]
        print(f"[{t.get('geo','?')}] {t.get('title','')} ({t.get('approxTrafficRaw','')}) | {news.get('title','')}")

    wh = os.environ.get("WEBHOOK_URL", "").strip()
    if wh and items:
        send_webhook(wh, items)
        print(f"Webhook notified with {len(items)} new breakout(s).")


if __name__ == "__main__":
    main()
