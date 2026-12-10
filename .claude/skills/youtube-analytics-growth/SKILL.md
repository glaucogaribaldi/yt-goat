---
name: youtube-analytics-growth
description: Analyze YouTube channel performance, retention, CTR, traffic sources, demographics, subscriber velocity, and competitor outliers using YouTube Analytics API v2 and public search/channel data. Produces actionable growth reports and weekly digests.
---

# YouTube Analytics & Growth Strategy

Use this skill to diagnose channel performance, identify breakout formats, spot retention drop-offs, benchmark competitors, and turn raw metrics into concrete editorial decisions (`scripts/yt_analytics.py`).

## Read-Only Guarantee

All commands in this skill are strictly read-only and safe to execute autonomously without modifying any channel state.

## Core Analyses

1. **Channel Health & KPI Overview (7d / 28d / 90d / 365d):**
   ```bash
   python3 scripts/yt_analytics.py overview --account <account_key> --channel-id <UC...> --days 28
   ```
   Metrics: `views`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`, `subscribersGained`, `subscribersLost`, `likes`, `comments`, `shares`.
2. **Top & Underperforming Videos + Format Split (Longform vs Shorts):**
   ```bash
   python3 scripts/yt_analytics.py top-videos --account <account_key> --channel-id <UC...> --days 28 --limit 25
   ```
3. **Traffic Sources & Search Discovery Audit:**
   ```bash
   python3 scripts/yt_analytics.py traffic-sources --account <account_key> --channel-id <UC...> --days 28
   ```
   Diagnose whether growth comes from `YT_SEARCH`, `RELATED_VIDEO` (Suggested), `BROWSE` (Home), `SHORTS`, or `EXT_URL`.
4. **Weekly Executive Digest:**
   ```bash
   python3 scripts/yt_analytics.py weekly-digest --account <account_key> --channel-id <UC...> --out report.md
   ```

## Strategic Diagnostic Playbook

- **High Impressions + Low CTR (< 4% Browse / < 6% Search):** Packaging problem -> trigger `youtube-seo-packaging` to test new title + thumbnail concepts.
- **High CTR + Steep Early Drop (< 50% at 30s):** Hook/intro mismatch -> cut filler intros, match the thumbnail promise in the first 5 seconds.
- **High Retention + Low Views:** Topic ceiling or weak search/browse metadata -> optimize titles/tags/playlists and pair 2–3 Shorts pointing via Related Video.
- **Shorts High Swipe-Away (> 35%):** First 1.5 seconds lack motion/visual hook -> recut entry point with `youtube-shorts-factory`.
- **Competitor Outlier Analysis:** Compare candidate topics against competitor videos with `views / channel_subscribers >= 3.0x` to spot breakout demand before scripting.
