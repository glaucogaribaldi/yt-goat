---
name: youtube-channel-bulk-ops
description: Hybrid YouTube Studio bulk operations via Chrome CDP WebSocket and Google Sheets sync. Use for live catalog dumps, Shorts Related Video linking (not exposed by YouTube Data API v3), pre-SEO backups, and editorial calendar management. Always requires user confirmation before any write or schedule action.
---

# YouTube Channel Bulk Operations (Hybrid API + Studio CDP)

Use this skill alongside `youtube-data-api` when you need capabilities YouTube's public Data API v3 does not expose — specifically **Shorts Related Video linking (`videoLinkageShortsAttribution`)**, multi-channel Brand Account Studio inspection, and **Google Sheets editorial calendar + metadata backup sync**.

## Mandatory Safety & Approval Gate

- **NEVER execute single or bulk mutations (scheduling, SEO edits, privacy changes, Related Video links) without explicit user approval.**
- Always run `--dry-run` first, present the full plan, and wait for user sign-off before running with `--confirm`.
- Always export a full **Backup Metadati Originali** to Google Sheets or local JSON before modifying live metadata.

## 1. Live Catalog Extraction via Chrome CDP (`scripts/yt_studio_cdp.mjs`)

1. Ensure Chrome is running with Remote Debugging (`--remote-debugging-port=18801` or `CDP_URL` env var) and logged into YouTube Studio.
2. Open `https://studio.youtube.com/channel/<CHANNEL_ID>/videos/upload?approve_browser_access=true` to bypass the headless browser interstitial.
3. Dump Longform, Shorts, and Playlists directly from `ytcp-video-row.video` / `ytcp-playlist-row.playlist` without opening individual video edit screens:
   ```bash
   node scripts/yt_studio_cdp.mjs dump --channel-id <UC...> --out catalog_live.json
   ```

## 2. Bulk Related Video Linking & 4-Phase Safe Scheduling

YouTube rejects `videoLinkageShortsAttribution` if the target Longform is `PRIVATE` or already `SCHEDULED`, and rejects raw unauthenticated `fetch('/youtubei/v1/creator/...')` (HTTP 401).

The hybrid script (`scripts/yt_studio_cdp.mjs apply`) intercepts YouTube Studio's genuine XHR save on an open `/video/<HOST_VIDEO_ID>/edit` page (preserving fresh `SAPISIDHASH` + BotGuard `attestationResponseData`) and executes in this exact 4-phase order:
1. **Phase 1 (Longform SEO + `UNLISTED`):** Apply SEO/Tags and temporarily set `PRIVATE` target Longforms to `UNLISTED`.
2. **Phase 2 (Shorts `No-MFK` + SEO + Related Video + Schedule):** Save A (`MDE_MADE_FOR_KIDS_TYPE_NOT_MFK` + SEO/Tags), Save B (`scheduledPublishing` + `videoLinkageShortsAttribution: { targetExternalVideoId: [longformId] }`).
3. **Phase 3 (Longform Schedule):** Schedule each Longform (`privacyState: PRIVATE` + `scheduledPublishing`).
4. **Phase 4 (Restore Host Video):** Restore the host edit-page video's original `madeForKids` and `privacyState`.

```bash
# Always preview first:
node scripts/yt_studio_cdp.mjs apply --plan plan.json --host-video <HOST_VID> --dry-run
# Only after explicit user approval:
node scripts/yt_studio_cdp.mjs apply --plan plan.json --host-video <HOST_VID> --confirm
```

## 3. Google Sheets Calendar & Backup Sync (`scripts/sheets_sync.py`)

- Always write with `valueInputOption="RAW"` so dates, IDs, and durations are never locale-corrupted.
- Maintain separate tabs: `Editorial Calendar`, `Longform`, `Shorts`, and `Backup Original Metadata`.
