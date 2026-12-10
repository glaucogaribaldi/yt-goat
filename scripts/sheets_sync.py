#!/usr/bin/env python3
"""
YT GOAT — Google Sheets Backup & Editorial Calendar Sync (RAW Mode)
Always preserves pre-SEO original metadata in a dedicated Backup tab.
"""
import argparse
import json
import os
from pathlib import Path
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build


def get_sheets_service(sa_key_path: str):
    creds = Credentials.from_service_account_file(
        sa_key_path,
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    return build("sheets", "v4", credentials=creds)


def cmd_backup(args):
    svc = get_sheets_service(args.sa_key)
    items = json.loads(Path(args.catalog).read_text(encoding="utf-8"))
    if isinstance(items, dict) and "items" in items:
        items = items["items"]

    tab = args.tab
    existing = svc.spreadsheets().values().get(spreadsheetId=args.sheet_id, range=f"'{tab}'!A:H").execute().get("values", [])
    seen_ids = {r[1] for r in existing[1:] if len(r) > 1}
    rows = []
    for v in items:
        vid = v.get("videoId") or v.get("id")
        if vid and vid not in seen_ids:
            rows.append([
                args.channel_label,
                vid,
                v.get("privacyStatus") or v.get("privacy", ""),
                v.get("publishAt") or v.get("dateLabel", ""),
                v.get("title", ""),
                v.get("description", ""),
                ", ".join(v.get("tags", [])) if isinstance(v.get("tags"), list) else str(v.get("tags", "")),
                str(v.get("views", 0)),
            ])
            seen_ids.add(vid)

    if not existing:
        header = [["Channel", "Video ID", "Status", "Date", "Original Title", "Original Description", "Original Tags", "Views Snapshot"]]
        svc.spreadsheets().values().update(spreadsheetId=args.sheet_id, range=f"'{tab}'!A1", valueInputOption="RAW", body={"values": header}).execute()

    if rows:
        svc.spreadsheets().values().append(
            spreadsheetId=args.sheet_id,
            range=f"'{tab}'!A1",
            valueInputOption="RAW",
            body={"values": rows},
        ).execute()
    print(f"Backed up {len(rows)} new video metadata rows into '{tab}' (RAW mode).")


def main():
    p = argparse.ArgumentParser(description="YT GOAT Google Sheets Backup & Sync (RAW mode)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("backup")
    s.add_argument("--sa-key", default=os.environ.get("GOOGLE_SHEETS_SA_KEY", ""))
    s.add_argument("--sheet-id", required=True)
    s.add_argument("--catalog", required=True)
    s.add_argument("--channel-label", default="Channel")
    s.add_argument("--tab", default="Backup Original Metadata")
    s.set_defaults(func=cmd_backup)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
