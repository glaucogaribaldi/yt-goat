#!/usr/bin/env python3
"""
YT GOAT — Onboarding & OAuth Setup Wizard
Guides any new user from zero to authenticated multi-account YouTube Data + Analytics API access.
Never commits or logs client secrets or refresh tokens.
"""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

try:
    import requests
except ImportError:
    print("Missing dependency: requests. Run: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(1)

SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",
]

DEFAULT_CONFIG_DIR = Path(os.environ.get("YT_GOAT_CONFIG_DIR", "./config"))


def load_client_secret(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    key = "installed" if "installed" in data else "web"
    return data[key]


def build_auth_url(client_id: str, redirect_uri: str = "http://localhost") -> str:
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
    }
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)


def extract_code(code_or_url: str) -> str:
    val = code_or_url.strip()
    if val.startswith("http://") or val.startswith("https://"):
        qs = parse_qs(urlparse(val).query)
        if "code" in qs and qs["code"]:
            return qs["code"][0]
        raise ValueError("No ?code=... parameter found in the pasted URL.")
    return val


def exchange_code(client: dict, code: str, redirect_uri: str = "http://localhost") -> dict:
    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": client["client_id"],
            "client_secret": client["client_secret"],
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def discover_channels(access_token: str) -> list:
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/channels",
        params={"part": "snippet,statistics,contentDetails", "mine": "true", "maxResults": 50},
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    resp.raise_for_status()
    items = resp.json().get("items", [])
    out = []
    for it in items:
        sn = it.get("snippet", {})
        st = it.get("statistics", {})
        out.append({
            "channel_id": it["id"],
            "title": sn.get("title", ""),
            "custom_url": sn.get("customUrl", ""),
            "subscribers": int(st.get("subscriberCount", 0)),
            "video_count": int(st.get("videoCount", 0)),
            "uploads_playlist": it.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads", ""),
        })
    return out


def cmd_auth_url(args):
    client = load_client_secret(Path(args.client_secret))
    url = build_auth_url(client["client_id"], args.redirect_uri)
    print("\n=== YT GOAT OAuth Authorization URL ===")
    print("Open this URL in your browser, sign in with your YouTube channel Google account, and click Allow.")
    print("After redirecting to http://localhost/?code=..., copy the full URL and run:")
    print(f"  python3 scripts/setup_wizard.py exchange --account {args.account} --client-secret {args.client_secret} --url '<PASTED_URL>'\n")
    print(url)


def cmd_exchange(args):
    config_dir = Path(args.config_dir)
    tokens_dir = config_dir / "tokens"
    tokens_dir.mkdir(parents=True, exist_ok=True)

    client = load_client_secret(Path(args.client_secret))
    code = extract_code(args.url)
    tok = exchange_code(client, code, args.redirect_uri)
    tok["client_id"] = client["client_id"]
    tok["client_secret"] = client["client_secret"]
    tok["token_uri"] = "https://oauth2.googleapis.com/token"
    tok["scopes"] = SCOPES

    token_path = tokens_dir / f"{args.account}.json"
    token_path.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    os.chmod(token_path, 0o600)
    print(f"Saved token securely (0600) to: {token_path}")

    channels = discover_channels(tok["access_token"])
    print(f"Discovered {len(channels)} channel(s) on account '{args.account}':")
    for ch in channels:
        print(f"  - {ch['title']} ({ch['channel_id']}) | {ch['custom_url']} | {ch['subscribers']} subs")

    reg_path = config_dir / "channels.local.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {"accounts": {}, "channels": []}
    reg["accounts"][args.account] = {
        "email": args.email or "",
        "token_file": str(token_path),
        "client_secret_file": str(Path(args.client_secret).resolve()),
    }
    existing_ids = {c["channel_id"] for c in reg["channels"]}
    for ch in channels:
        if ch["channel_id"] not in existing_ids:
            ch["account"] = args.account
            ch["role"] = "owner"
            ch["default_language"] = args.lang
            ch["timezone"] = args.timezone
            ch["sheet_id"] = ""
            reg["channels"].append(ch)
            existing_ids.add(ch["channel_id"])

    reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
    os.chmod(reg_path, 0o600)
    print(f"Updated local registry (0600, gitignored): {reg_path}")


def cmd_check(args):
    config_dir = Path(args.config_dir)
    reg_path = config_dir / "channels.local.json"
    print("=== YT GOAT Environment Check ===")
    print("Config dir:", config_dir.resolve())
    if not reg_path.exists():
        print("Status: NOT CONFIGURED — run `python3 scripts/setup_wizard.py auth-url ...` to start onboarding.")
        sys.exit(0)
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    print(f"Accounts configured: {len(reg.get('accounts', {}))}")
    print(f"Channels registered: {len(reg.get('channels', []))}")
    for acc, info in reg.get("accounts", {}).items():
        tfile = Path(info.get("token_file", ""))
        print(f"  Account '{acc}': token={'OK' if tfile.exists() else 'MISSING'}")


def main():
    p = argparse.ArgumentParser(description="YT GOAT Onboarding & Multi-Account OAuth Wizard")
    p.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR))
    sub = p.add_subparsers(dest="cmd", required=True)

    p_url = sub.add_parser("auth-url", help="Generate OAuth consent URL for a Google account")
    p_url.add_argument("--account", required=True, help="Short local label (e.g. main, brand1)")
    p_url.add_argument("--client-secret", required=True, help="Path to Google OAuth client_secret.json")
    p_url.add_argument("--redirect-uri", default="http://localhost")
    p_url.set_defaults(func=cmd_auth_url)

    p_ex = sub.add_parser("exchange", help="Exchange pasted redirect URL or code for tokens & discover channels")
    p_ex.add_argument("--account", required=True)
    p_ex.add_argument("--client-secret", required=True)
    p_ex.add_argument("--url", required=True, help="Full http://localhost/?code=... URL or raw code")
    p_ex.add_argument("--email", default="")
    p_ex.add_argument("--lang", default="en")
    p_ex.add_argument("--timezone", default="Europe/Rome")
    p_ex.add_argument("--redirect-uri", default="http://localhost")
    p_ex.set_defaults(func=cmd_exchange)

    p_chk = sub.add_parser("check", help="Check local YT GOAT configuration status")
    p_chk.set_defaults(func=cmd_check)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
