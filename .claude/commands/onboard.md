# /onboard — YT GOAT Zero-to-Ready Onboarding

Guide the user interactively through setting up YT GOAT from scratch:

1. Check the local environment (`python3 --version`, `ffmpeg -version`, `node --version`, `config/channels.local.json`, `.env`).
2. If `config/channels.local.json` does not exist yet:
   - Ask the user for their preferred language, timezone, and how many Google accounts / YouTube channels they want to connect.
   - Guide them through `ONBOARDING.md` (creating `config/client_secret.json` in Google Cloud Console with YouTube Data API v3 + YouTube Analytics API v2 enabled).
   - Generate the OAuth consent URL using `python3 scripts/setup_wizard.py auth-url --account <label> --client-secret ./config/client_secret.json`.
   - Once the user pastes the `http://localhost/?code=...` redirect URL, run `scripts/setup_wizard.py exchange` to save the token (`0600`) and auto-discover all channels.
   - Ask for each channel's editorial profile (niche, target languages, posting cadence, Made-for-Kids policy, optional Google Sheet ID).
3. Run `python3 scripts/setup_wizard.py check` to confirm everything is ready and remind the user of YT GOAT's mandatory confirmation rule before any single or bulk schedule/edit.
