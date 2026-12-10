#!/usr/bin/env python3
"""
YT GOAT — YouTube Data API v3 CLI
Enforces safety-by-default: all mutating commands run in --dry-run mode unless --confirm is explicitly passed.
"""
import argparse
import json
import os
import sys
from pathlib import Path
import requests

DEFAULT_CONFIG_DIR = Path(os.environ.get("YT_GOAT_CONFIG_DIR", "./config"))
API_BASE = "https://www.googleapis.com/youtube/v3"


def get_access_token(account: str, config_dir: Path) -> str:
    reg_path = config_dir / "channels.local.json"
    token_path = config_dir / "tokens" / f"{account}.json"
    if reg_path.exists():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        acc_cfg = reg.get("accounts", {}).get(account, {})
        if acc_cfg.get("token_file"):
            token_path = Path(acc_cfg["token_file"])
    if not token_path.exists():
        raise FileNotFoundError(f"Token not found for account '{account}' at {token_path}. Run setup_wizard.py first.")
    tok = json.loads(token_path.read_text(encoding="utf-8"))
    if tok.get("refresh_token") and tok.get("client_id") and tok.get("client_secret"):
        r = requests.post(
            tok.get("token_uri", "https://oauth2.googleapis.com/token"),
            data={
                "client_id": tok["client_id"],
                "client_secret": tok["client_secret"],
                "refresh_token": tok["refresh_token"],
                "grant_type": "refresh_token",
            },
            timeout=20,
        )
        if r.status_code == 200:
            tok["access_token"] = r.json()["access_token"]
            token_path.write_text(json.dumps(tok, indent=2), encoding="utf-8")
            os.chmod(token_path, 0o600)
    return tok["access_token"]


def yt_get(token: str, endpoint: str, params: dict) -> dict:
    r = requests.get(f"{API_BASE}/{endpoint}", params=params, headers={"Authorization": f"Bearer {token}"}, timeout=30)
    r.raise_for_status()
    return r.json()


def yt_put(token: str, endpoint: str, params: dict, body: dict) -> dict:
    r = requests.put(
        f"{API_BASE}/{endpoint}",
        params=params,
        json=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def yt_post(token: str, endpoint: str, params: dict, body: dict) -> dict:
    r = requests.post(
        f"{API_BASE}/{endpoint}",
        params=params,
        json=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def cmd_channels(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    data = yt_get(tok, "channels", {"part": "snippet,statistics,contentDetails", "mine": "true", "maxResults": 50})
    out = []
    for it in data.get("items", []):
        out.append({
            "id": it["id"],
            "title": it["snippet"]["title"],
            "handle": it["snippet"].get("customUrl", ""),
            "subscribers": int(it["statistics"].get("subscriberCount", 0)),
            "views": int(it["statistics"].get("viewCount", 0)),
            "videos": int(it["statistics"].get("videoCount", 0)),
            "uploadsPlaylist": it["contentDetails"]["relatedPlaylists"]["uploads"],
        })
    print(json.dumps(out, indent=2, ensure_ascii=False))


def cmd_list_videos(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    ch = yt_get(tok, "channels", {"part": "contentDetails", "id": args.channel_id})
    items = ch.get("items", [])
    if not items:
        raise ValueError(f"Channel not found: {args.channel_id}")
    uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    video_ids = []
    page_token = None
    while len(video_ids) < args.max_results:
        params = {"part": "contentDetails", "playlistId": uploads_pl, "maxResults": min(50, args.max_results - len(video_ids))}
        if page_token:
            params["pageToken"] = page_token
        res = yt_get(tok, "playlistItems", params)
        for it in res.get("items", []):
            video_ids.append(it["contentDetails"]["videoId"])
        page_token = res.get("nextPageToken")
        if not page_token:
            break

    videos = []
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i:i + 50]
        res = yt_get(tok, "videos", {"part": "snippet,status,statistics,contentDetails", "id": ",".join(chunk)})
        for v in res.get("items", []):
            sn = v.get("snippet", {})
            st = v.get("status", {})
            stat = v.get("statistics", {})
            videos.append({
                "videoId": v["id"],
                "title": sn.get("title", ""),
                "description": sn.get("description", ""),
                "tags": sn.get("tags", []),
                "categoryId": sn.get("categoryId", ""),
                "publishedAt": sn.get("publishedAt", ""),
                "privacyStatus": st.get("privacyStatus", ""),
                "publishAt": st.get("publishAt", ""),
                "madeForKids": st.get("madeForKids"),
                "selfDeclaredMadeForKids": st.get("selfDeclaredMadeForKids"),
                "duration": v.get("contentDetails", {}).get("duration", ""),
                "views": int(stat.get("viewCount", 0)),
                "likes": int(stat.get("likeCount", 0)),
                "comments": int(stat.get("commentCount", 0)),
            })

    if args.out:
        Path(args.out).write_text(json.dumps(videos, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Exported {len(videos)} videos to {args.out}")
    else:
        print(json.dumps(videos, indent=2, ensure_ascii=False))


def cmd_update_seo(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    cur = yt_get(tok, "videos", {"part": "snippet,status", "id": args.video_id}).get("items", [])
    if not cur:
        raise ValueError(f"Video not found: {args.video_id}")
    v = cur[0]
    sn = v["snippet"]
    st = v["status"]

    new_title = args.title if args.title is not None else sn["title"]
    new_desc = Path(args.desc_file).read_text(encoding="utf-8") if args.desc_file else sn.get("description", "")
    new_tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags is not None else sn.get("tags", [])

    preview = {
        "mode": "EXECUTE" if args.confirm else "DRY_RUN (pass --confirm after user approval)",
        "videoId": args.video_id,
        "oldTitle": sn["title"],
        "newTitle": new_title,
        "descChars": len(new_desc),
        "tagsCount": len(new_tags),
        "madeForKids": args.made_for_kids if args.made_for_kids is not None else st.get("selfDeclaredMadeForKids"),
    }
    print(json.dumps(preview, indent=2, ensure_ascii=False))
    if not args.confirm:
        return

    body = {
        "id": args.video_id,
        "snippet": {
            "title": new_title,
            "description": new_desc,
            "tags": new_tags,
            "categoryId": args.category_id or sn.get("categoryId", "10"),
        },
        "status": {
            "privacyStatus": st.get("privacyStatus", "private"),
        },
    }
    if sn.get("defaultLanguage"):
        body["snippet"]["defaultLanguage"] = sn["defaultLanguage"]
    if args.made_for_kids is not None:
        body["status"]["selfDeclaredMadeForKids"] = args.made_for_kids == "true"

    res = yt_put(tok, "videos", {"part": "snippet,status"}, body)
    print("UPDATED OK:", res["id"], "|", res["snippet"]["title"])


def cmd_schedule(args):
    plan = json.loads(Path(args.batch).read_text(encoding="utf-8"))
    print(f"=== SCHEDULE PLAN ({len(plan)} items) | mode={'EXECUTE' if args.confirm else 'DRY_RUN'} ===")
    for item in plan:
        print(f"  - {item['videoId']} -> publishAt={item['publishAt']} | MFK={item.get('selfDeclaredMadeForKids', 'keep')} | title={item.get('title', '(keep)')[:55]}")
    if not args.confirm:
        print("\nDRY RUN ONLY. Present this plan to the user and re-run with --confirm after explicit approval.")
        return

    tok = get_access_token(args.account, Path(args.config_dir))
    results = []
    for item in plan:
        vid = item["videoId"]
        cur = yt_get(tok, "videos", {"part": "snippet,status", "id": vid})["items"][0]
        sn = cur["snippet"]
        body = {
            "id": vid,
            "snippet": {
                "title": item.get("title", sn["title"]),
                "description": item.get("description", sn.get("description", "")),
                "tags": item.get("tags", sn.get("tags", [])),
                "categoryId": item.get("categoryId", sn.get("categoryId", "10")),
            },
            "status": {
                "privacyStatus": "private",
                "publishAt": item["publishAt"],
            },
        }
        if "selfDeclaredMadeForKids" in item:
            body["status"]["selfDeclaredMadeForKids"] = bool(item["selfDeclaredMadeForKids"])
        res = yt_put(tok, "videos", {"part": "snippet,status"}, body)
        results.append({"videoId": vid, "publishAt": res["status"].get("publishAt"), "ok": True})
    print(json.dumps(results, indent=2, ensure_ascii=False))


def cmd_playlists(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    res = yt_get(tok, "playlists", {"part": "snippet,contentDetails,status", "channelId": args.channel_id, "maxResults": 50})
    out = [{
        "id": p["id"],
        "title": p["snippet"]["title"],
        "privacy": p["status"]["privacyStatus"],
        "itemCount": p["contentDetails"]["itemCount"],
    } for p in res.get("items", [])]
    print(json.dumps(out, indent=2, ensure_ascii=False))


def cmd_playlist_add(args):
    if not args.confirm:
        print(f"DRY RUN: Would add video {args.video_id} to playlist {args.playlist_id}. Pass --confirm after approval.")
        return
    tok = get_access_token(args.account, Path(args.config_dir))
    res = yt_post(tok, "playlistItems", {"part": "snippet"}, {
        "snippet": {
            "playlistId": args.playlist_id,
            "resourceId": {"kind": "youtube#video", "videoId": args.video_id},
        }
    })
    print("ADDED TO PLAYLIST:", res["id"])


def cmd_comments(args):
    tok = get_access_token(args.account, Path(args.config_dir))
    res = yt_get(tok, "commentThreads", {"part": "snippet", "videoId": args.video_id, "maxResults": min(args.limit, 100), "order": "time"})
    out = []
    for it in res.get("items", []):
        top = it["snippet"]["topLevelComment"]["snippet"]
        out.append({
            "author": top.get("authorDisplayName"),
            "publishedAt": top.get("publishedAt"),
            "likes": top.get("likeCount"),
            "text": top.get("textOriginal"),
        })
    print(json.dumps(out, indent=2, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description="YT GOAT YouTube Data API v3 CLI (Safety-First)")
    p.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR))
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("channels")
    s.add_argument("--account", required=True)
    s.set_defaults(func=cmd_channels)

    s = sub.add_parser("list-videos")
    s.add_argument("--account", required=True)
    s.add_argument("--channel-id", required=True)
    s.add_argument("--max-results", type=int, default=200)
    s.add_argument("--out", default="")
    s.set_defaults(func=cmd_list_videos)

    s = sub.add_parser("update-seo")
    s.add_argument("--account", required=True)
    s.add_argument("--video-id", required=True)
    s.add_argument("--title", default=None)
    s.add_argument("--desc-file", default="")
    s.add_argument("--tags", default=None)
    s.add_argument("--category-id", default="")
    s.add_argument("--made-for-kids", choices=["true", "false"], default=None)
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--confirm", action="store_true")
    s.set_defaults(func=cmd_update_seo)

    s = sub.add_parser("schedule")
    s.add_argument("--account", required=True)
    s.add_argument("--batch", required=True, help="JSON file with list of {videoId, publishAt, ...}")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--confirm", action="store_true")
    s.set_defaults(func=cmd_schedule)

    s = sub.add_parser("playlists")
    s.add_argument("--account", required=True)
    s.add_argument("--channel-id", required=True)
    s.set_defaults(func=cmd_playlists)

    s = sub.add_parser("playlist-add")
    s.add_argument("--account", required=True)
    s.add_argument("--playlist-id", required=True)
    s.add_argument("--video-id", required=True)
    s.add_argument("--confirm", action="store_true")
    s.set_defaults(func=cmd_playlist_add)

    s = sub.add_parser("comments")
    s.add_argument("--account", required=True)
    s.add_argument("--video-id", required=True)
    s.add_argument("--limit", type=int, default=30)
    s.set_defaults(func=cmd_comments)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
