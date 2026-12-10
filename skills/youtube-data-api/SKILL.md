---
name: youtube-data-api
description: Manage YouTube channels, uploads, SEO metadata (titles, descriptions, tags), playlists, captions, comments, and scheduling via the official YouTube Data API v3. Enforces mandatory human confirmation before any single or bulk write/schedule mutation.
---

# YouTube Data API v3 Operations

Use this skill for fast, deterministic YouTube channel management via the official Google YouTube Data API v3 (`scripts/yt_api.py`).

## Mandatory Safety & Approval Gate

- **NEVER execute a state-changing mutation without explicit user approval.**
- Before scheduling (single video OR bulk), updating live titles/descriptions/tags, changing privacy (`public`/`unlisted`/`private`), deleting items, or posting public comment replies:
  1. Run in `--dry-run` mode first and show the exact table of proposed changes (Video ID, Channel, Action, Old -> New value, Scheduled Date/Time & Timezone).
  2. Ask the user for explicit confirmation (`--confirm` is only passed after approval).
- Always save a pre-edit metadata backup before any bulk SEO update.

## Core Workflows

1. **Discover authenticated channels & quotas:**
   ```bash
   python3 scripts/yt_api.py channels --account <account_key>
   ```
2. **Audit catalog (Longform & Shorts, privacy, scheduled dates, views, MFK):**
   ```bash
   python3 scripts/yt_api.py list-videos --account <account_key> --channel-id <UC...> --out catalog.json
   ```
3. **Preview & apply SEO metadata (Title, Description, Tags, Category, Default Language):**
   ```bash
   python3 scripts/yt_api.py update-seo --account <account_key> --video-id <ID> --title "..." --desc-file desc.txt --tags "tag1,tag2" --dry-run
   # After explicit user approval:
   python3 scripts/yt_api.py update-seo --account <account_key> --video-id <ID> --title "..." --desc-file desc.txt --tags "tag1,tag2" --confirm
   ```
4. **Schedule single video or bulk batch (`publishAt` ISO-8601 + `madeForKids`):**
   - Remember: YouTube API requires `privacyStatus: "private"` whenever `publishAt` is set.
   - Always pass explicit timezone offsets (e.g. `2027-01-15T15:00:00+01:00`).
   ```bash
   python3 scripts/yt_api.py schedule --account <account_key> --batch schedule_plan.json --dry-run
   # After explicit user approval:
   python3 scripts/yt_api.py schedule --account <account_key> --batch schedule_plan.json --confirm
   ```
5. **Manage Playlists & Comments:**
   ```bash
   python3 scripts/yt_api.py playlists --account <account_key> --channel-id <UC...>
   python3 scripts/yt_api.py playlist-add --account <account_key> --playlist-id <PL...> --video-id <ID> --confirm
   python3 scripts/yt_api.py comments --account <account_key> --video-id <ID> --limit 30
   ```

## Quota & Reliability Notes

- Default Google Cloud daily quota is **10,000 units/day** (`videos.list` = 1 unit, `videos.update` = 50 units, `videos.insert` = 1600 units, `playlistItems.insert` = 50 units).
- Always fetch existing `snippet` and `status` before calling `videos.update` so untouched fields (`categoryId`, `defaultLanguage`, `tags`) are preserved intact.
- For Shorts **Related Video** linking (`videoLinkageShortsAttribution`), YouTube Data API v3 does not expose the field — pair this skill with `youtube-channel-bulk-ops` (`scripts/yt_studio_cdp.mjs`) for the hybrid flow.
