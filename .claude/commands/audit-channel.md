# /audit-channel — Full YouTube Channel & Analytics Diagnostic

Run a strictly read-only audit on the target channel ($ARGUMENTS):

1. Check `config/channels.local.json` to resolve the target account and `channel_id`. If unconfigured, direct the user to `/onboard`.
2. Export the live catalog via `python3 scripts/yt_api.py list-videos` (or `node scripts/yt_studio_cdp.mjs dump` if Chrome CDP is active).
3. Run 28-day analytics via `python3 scripts/yt_analytics.py overview`, `top-videos`, and `traffic-sources`.
4. Audit titles, descriptions (raw `**` Markdown, CTA presence, hashtags), tags, MFK settings, and Shorts-to-Longform linkage.
5. Present a prioritized action plan (Quick Wins, Packaging/CTR fixes, Retention issues, Editorial Calendar gaps). Do NOT execute any live edits without explicit user approval.
