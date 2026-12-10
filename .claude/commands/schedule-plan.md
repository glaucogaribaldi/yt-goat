# /schedule-plan — Editorial Scheduling (Mandatory Dry-Run & Approval Gate)

Prepare and safely schedule a single video or bulk release batch ($ARGUMENTS):

1. Inspect the target channel's existing scheduled releases to avoid slot collisions and align with peak audience hours and seasonal dates.
2. Back up original metadata first (`scripts/sheets_sync.py backup` or local JSON snapshot).
3. Generate the JSON schedule plan and run the command in **`--dry-run` mode** first (`scripts/yt_api.py schedule --dry-run` or `node scripts/yt_studio_cdp.mjs apply --dry-run`).
4. Present the full table (Video ID, Format, Title, MFK, Related Video, Date/Time + Timezone) and **STOP to ask the user for explicit confirmation**.
5. Execute with `--confirm` ONLY after the user explicitly approves, then run a live post-execution check.
