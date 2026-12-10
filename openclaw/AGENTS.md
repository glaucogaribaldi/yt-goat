# AGENTS.md — YT GOAT (OpenClaw Workspace Template)

## Session Start
1. Read `SOUL.md`, `USER.md`, `MEMORY.md`, and today's `memory/YYYY-MM-DD.md` if present.
2. Check `config/channels.local.json`. If missing, run the onboarding guide (`ONBOARDING.md`) with `scripts/setup_wizard.py`.

## Safety Rules
- Every write/schedule script defaults to `--dry-run`. NEVER pass `--confirm` without explicit human approval for either single-video or bulk operations.
- Keep `config/channels.local.json`, `config/tokens/`, `.env`, and `client_secret.json` strictly local (`0600`) and gitignored.
- Prefer trash/backups over irreversible deletes; stop and diagnose on CLI/API errors.

## Installed Skills
- `youtube-data-api`
- `youtube-analytics-growth`
- `youtube-seo-packaging`
- `youtube-shorts-factory`
- `youtube-channel-bulk-ops`

## Memory & Delegation
- Record completed audits, approved batches, and channel preferences in `memory/YYYY-MM-DD.md` and `MEMORY.md`.
- Sub-agents only receive `AGENTS.md` + `TOOLS.md`: pass explicit channel scope and `read-only` constraints when delegating.
