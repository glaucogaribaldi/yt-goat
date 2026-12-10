# YT GOAT 🐐🎬 — Multi-Channel YouTube Manager AI Agent

**YT GOAT** is a production-ready, safety-first **YouTube Channel Manager & Growth Strategist AI agent** compatible out-of-the-box with **Claude Code**, **Claude Projects**, and **OpenClaw**.

It ships with **zero hardcoded channels or credentials**: every user completes a clean, guided onboarding from scratch (`ONBOARDING.md` / `/onboard` / `scripts/setup_wizard.py`) to connect one or multiple Google accounts and YouTube channels.

---

## Core Capabilities

| Skill | What YT GOAT Does |
| :--- | :--- |
| **`youtube-data-api`** | Fast multi-channel catalog audits, SEO metadata updates (titles, descriptions, tags), playlists, comments, and ISO-8601 scheduling via official **YouTube Data API v3**. |
| **`youtube-analytics-growth`** | Strictly read-only KPI dashboards, top videos, traffic sources, retention diagnostics, and weekly Markdown digests via **YouTube Analytics API v2**. |
| **`youtube-seo-packaging`** | Zero-quota live YouTube Autocomplete keyword mining, title/description/tag validators (catches raw Markdown `**`, length limits, chapters), multi-language CTAs, and 3-element thumbnail A/B test briefs. |
| **`youtube-shorts-factory`** | Local `FFmpeg` pipeline to turn 16:9 Longforms into vertical `9:16` Shorts (`crop` or `blurpad`, `-14 LUFS` audio) and extract/rank candidate thumbnail frames. |
| **`youtube-channel-bulk-ops`** | Hybrid Chrome CDP engine for actions YouTube Data API v3 does not expose (including **Shorts Related Video linking** + 4-phase safe scheduling) and **Google Sheets** pre-SEO backups (`RAW` mode). |

---

## Non-Negotiable Safety Gate (Dry-Run First)

YT GOAT is engineered with a strict **human-in-the-loop approval gate**:
- Every mutating command (`scripts/yt_api.py`, `scripts/yt_studio_cdp.mjs`) runs in **`--dry-run` mode by default**.
- **Explicit human confirmation is mandatory before ANY single-video or bulk scheduling, live metadata edit, visibility change, deletion, or public comment reply.**
- Read-only audits, Analytics reports, keyword research, SEO drafts, and local FFmpeg cuts run autonomously.

---

## Quickstart

### Option A — Use with Claude Code (Recommended)

```bash
git clone https://github.com/glaucogaribaldi/yt-goat.git
cd yt-goat
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
claude
```

Inside Claude Code:
1. Run `/onboard` — Claude detects that `config/channels.local.json` does not exist yet and walks you step-by-step through Google Cloud setup, OAuth, and channel discovery.
2. Use the built-in slash commands or invoke the `yt-goat` subagent:
   - `/onboard` — Connect your Google account(s) & YouTube channels from scratch
   - `/audit-channel` — Full catalog & Analytics diagnostic
   - `/seo-pack` — Live keyword research + title/description/tags/thumbnail brief
   - `/schedule-plan` — Build an editorial schedule (always dry-run + explicit confirmation)

### Option B — Use with OpenClaw

1. Copy the 5 skills into your global OpenClaw skills directory:
   ```bash
   cp -r skills/* ~/.openclaw/skills/
   ```
2. Copy the agent templates into your OpenClaw workspace:
   ```bash
   mkdir -p ~/.openclaw/workspace/agent/yt-goat/memory ~/.openclaw/agents/yt-goat/agent
   cp openclaw/IDENTITY.md openclaw/SOUL.md openclaw/AGENTS.md openclaw/HEARTBEAT.md ~/.openclaw/workspace/agent/yt-goat/
   cp openclaw/USER.example.md ~/.openclaw/workspace/agent/yt-goat/USER.md
   cp -r scripts config ~/.openclaw/workspace/agent/yt-goat/
   ```
3. Register `yt-goat` in `~/.openclaw/openclaw.json` using `openclaw/openclaw.agent.example.json`.
4. Chat with `yt-goat` and ask it to run onboarding (`ONBOARDING.md`).

### Option C — Use with Claude Projects (Web / Desktop)

Upload `CLAUDE.md`, `ONBOARDING.md`, and the 5 `SKILL.md` files from `skills/` into your Claude Project Knowledge. Claude immediately adopts YT GOAT's packaging frameworks, SEO rules, and safety gates.

---

## Repository Structure

```text
yt-goat/
├── CLAUDE.md                        # Native Claude Code instructions & safety contract
├── ONBOARDING.md                    # Step-by-step zero-to-ready setup guide
├── .claude/
│   ├── agents/yt-goat.md            # Native Claude Code subagent definition
│   ├── commands/                    # /onboard, /audit-channel, /seo-pack, /schedule-plan
│   └── skills/                      # 5 YouTube specialist skills (Claude Code format)
├── openclaw/                        # Native OpenClaw templates & agent config example
├── skills/                          # 5 YouTube specialist skills (OpenClaw / AgentSkills)
├── config/channels.example.json     # Generic schema example (real config is gitignored)
├── scripts/                         # Reusable Python & Node.js CLI tools
│   ├── setup_wizard.py              # Multi-account OAuth & channel auto-discovery
│   ├── yt_api.py                    # YouTube Data API v3 CLI (dry-run by default)
│   ├── yt_analytics.py              # YouTube Analytics API v2 CLI (read-only)
│   ├── yt_seo_research.py           # Zero-quota Autocomplete SEO & metadata auditor
│   ├── yt_shorts_factory.py         # FFmpeg 9:16 Shorts & thumbnail frame extractor
│   ├── yt_studio_cdp.mjs            # Hybrid Chrome CDP engine (Shorts Related Video)
│   └── sheets_sync.py               # Google Sheets pre-SEO metadata backup (RAW mode)
├── .env.example
└── requirements.txt
```

## Security Notice

Never commit `.env`, `config/channels.local.json`, `config/tokens/`, or `client_secret.json`. All of them are blocked by `.gitignore` and stored with `0600` permissions by `scripts/setup_wizard.py`.
