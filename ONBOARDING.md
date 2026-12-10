# YT GOAT — Zero-to-Ready Onboarding Guide 🐐

Follow these steps to connect your own YouTube channel(s) from scratch. YT GOAT ships with **no pre-configured channels or credentials**.

---

## Step 1 — Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Optional tools:
- **FFmpeg** (`brew install ffmpeg` or `sudo apt install ffmpeg`) — required for `scripts/yt_shorts_factory.py`.
- **Node.js 22+** — required for `scripts/yt_studio_cdp.mjs` (hybrid Chrome CDP Shorts Related Video linking).

---

## Step 2 — Create Google Cloud OAuth Credentials (5 Minutes, Free)

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create or select a project.
2. Enable these APIs in **APIs & Services -> Library**:
   - **YouTube Data API v3** (`youtube.googleapis.com`)
   - **YouTube Analytics API** (`youtubeanalytics.googleapis.com`)
   - *(Optional)* **Google Sheets API** (`sheets.googleapis.com`) if you want automated Sheet backups & calendars.
3. Configure the **OAuth Consent Screen** (External, Testing mode -> add your Google email(s) under **Test users**).
4. Go to **APIs & Services -> Credentials -> Create Credentials -> OAuth client ID -> Desktop app**.
5. Download the JSON file and save it locally as `config/client_secret.json` *(gitignored)*.

---

## Step 3 — Authorize Each Google Account & Auto-Discover Channels

Run the setup wizard once per Google account that owns or manages your YouTube channels:

```bash
# 1. Generate the consent URL
python3 scripts/setup_wizard.py auth-url \
  --account primary \
  --client-secret ./config/client_secret.json
```

Open the printed URL in your browser, log into the Google account, and click **Allow**.
Your browser will redirect to `http://localhost/?code=...` (an empty/connection-refused page — that is expected). Copy the full URL from the address bar and run:

```bash
# 2. Exchange the code for refresh tokens & auto-discover channels
python3 scripts/setup_wizard.py exchange \
  --account primary \
  --client-secret ./config/client_secret.json \
  --email "you@example.com" \
  --lang en \
  --timezone "Europe/Rome" \
  --url "http://localhost/?code=PASTE_FULL_URL_HERE"
```

Repeat with `--account brand2`, `--account agency`, etc. if you manage multiple Google accounts.

Verify your setup:
```bash
python3 scripts/setup_wizard.py check
```

---

## Step 4 — Optional: Google Sheets Backup & Hybrid Studio CDP

### Google Sheets Pre-SEO Backup (Optional)
1. Create a Google Cloud Service Account, download its JSON key to `config/sheets_service_account.json`, and share your editorial Google Sheet with the Service Account email (Editor).
2. Add your `sheet_id` to the channel entry in `config/channels.local.json`.

### Chrome CDP for Shorts Related Video Linking (Optional)
YouTube Data API v3 does not expose the Shorts **Related Video** link field. To use the hybrid Studio engine:
1. Start Chrome with `--remote-debugging-port=18801` and log into `https://studio.youtube.com`.
2. Set `YT_GOAT_CDP_URL=http://127.0.0.1:18801` in `.env`.

---

## Step 5 — Run Your First Read-Only Audit

```bash
# Check channels
python3 scripts/yt_api.py channels --account primary

# Export catalog snapshot
python3 scripts/yt_api.py list-videos --account primary --channel-id UCxxxxxxxxxxxxxxxxxxxxxx --out catalog.json

# Run 28-day analytics overview
python3 scripts/yt_analytics.py overview --account primary --channel-id UCxxxxxxxxxxxxxxxxxxxxxx --days 28
```

You are now ready! Remember: **YT GOAT will always show a `--dry-run` preview and ask for your explicit approval before scheduling or editing any single video or bulk batch.**
