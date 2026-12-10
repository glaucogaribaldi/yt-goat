#!/usr/bin/env python3
"""
YT GOAT — YouTube Analytics API v2 CLI (Strictly Read-Only)
Pulls channel KPIs, top videos, traffic sources, and generates weekly executive markdown digests.
"""
import argparse
import json
import os
from datetime import date, timedelta
from pathlib import Path
import requests

from yt_api import get_access_token, DEFAULT_CONFIG_DIR

ANALYTICS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"


def query_analytics(token: str, params: dict) -> dict:
    r = requests.get(ANALYTICS_URL, params=params, headers={"Authorization": f"Bearer {token}"}, timeout=30)
    r.raise_for_status()
    return r.json()


def date_window(days: int):
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=max(1, days - 1))
    return start.isoformat(), end.isoformat()


def rows_to_dicts(payload: dict) -> list:
    cols = [c["name"] for c in payload.get("columnHeaders", [])]
    return [dict(zip(cols, row)) for row in payload.get("rows", [])]


def cmd_overview(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    s, e = date_window(args.days)
    res = query_analytics(tok, {
        "ids": f"channel=={args.channel_id}",
        "startDate": s,
        "endDate": e,
        "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares",
    })
    print(json.dumps({"window": [s, e], "overview": rows_to_dicts(res)}, indent=2))


def cmd_top_videos(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    s, e = date_window(args.days)
    res = query_analytics(tok, {
        "ids": f"channel=={args.channel_id}",
        "startDate": s,
        "endDate": e,
        "dimensions": "video",
        "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,likes",
        "sort": "-views",
        "maxResults": args.limit,
    })
    print(json.dumps({"window": [s, e], "topVideos": rows_to_dicts(res)}, indent=2))


def cmd_traffic_sources(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    s, e = date_window(args.days)
    res = query_analytics(tok, {
        "ids": f"channel=={args.channel_id}",
        "startDate": s,
        "endDate": e,
        "dimensions": "insightTrafficSourceType",
        "metrics": "views,estimatedMinutesWatched",
        "sort": "-views",
    })
    print(json.dumps({"window": [s, e], "trafficSources": rows_to_dicts(res)}, indent=2))


def cmd_weekly_digest(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    s, e = date_window(7)
    ov = rows_to_dicts(query_analytics(tok, {
        "ids": f"channel=={args.channel_id}",
        "startDate": s,
        "endDate": e,
        "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,shares",
    }))
    top = rows_to_dicts(query_analytics(tok, {
        "ids": f"channel=={args.channel_id}",
        "startDate": s,
        "endDate": e,
        "dimensions": "video",
        "metrics": "views,estimatedMinutesWatched,averageViewPercentage,subscribersGained",
        "sort": "-views",
        "maxResults": 10,
    }))
    tr = rows_to_dicts(query_analytics(tok, {
        "ids": f"channel=={args.channel_id}",
        "startDate": s,
        "endDate": e,
        "dimensions": "insightTrafficSourceType",
        "metrics": "views",
        "sort": "-views",
    }))

    k = ov[0] if ov else {}
    net_subs = int(k.get("subscribersGained", 0)) - int(k.get("subscribersLost", 0))
    lines = [
        f"# YT GOAT Weekly Digest — `{args.channel_id}` ({s} -> {e})",
        "",
        "## Core KPIs",
        f"- **Views:** {k.get('views', 0):,}",
        f"- **Watch Time (hours):** {round(float(k.get('estimatedMinutesWatched', 0)) / 60, 1):,}",
        f"- **Avg View Duration:** {k.get('averageViewDuration', 0)}s ({round(float(k.get('averageViewPercentage', 0)), 1)}%)",
        f"- **Net Subscribers:** {net_subs:+d} (+{k.get('subscribersGained', 0)} / -{k.get('subscribersLost', 0)})",
        f"- **Likes / Shares:** {k.get('likes', 0)} / {k.get('shares', 0)}",
        "",
        "## Top 10 Videos",
    ]
    for r in top:
        lines.append(f"- `{r['video']}` — **{r['views']:,}** views | {round(float(r['averageViewPercentage']), 1)}% avg viewed | +{r['subscribersGained']} subs")
    lines.append("")
    lines.append("## Traffic Sources")
    for r in tr:
        lines.append(f"- `{r['insightTrafficSourceType']}`: **{r['views']:,}** views")

    md = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"Digest written to {args.out}")
    else:
        print(md)


def main():
    p = argparse.ArgumentParser(description="YT GOAT YouTube Analytics API v2 CLI (Read-Only)")
    p.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR))
    sub = p.add_subparsers(dest="cmd", required=True)

    for name, fn, extra in [
        ("overview", cmd_overview, False),
        ("top-videos", cmd_top_videos, True),
        ("traffic-sources", cmd_traffic_sources, False),
        ("weekly-digest", cmd_weekly_digest, False),
    ]:
        s = sub.add_parser(name)
        s.add_argument("--account", required=True)
        s.add_argument("--channel-id", required=True)
        if name != "weekly-digest":
            s.add_argument("--days", type=int, default=28)
        if extra:
            s.add_argument("--limit", type=int, default=20)
        if name == "weekly-digest":
            s.add_argument("--out", default="")
        s.set_defaults(func=fn)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
