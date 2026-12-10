#!/usr/bin/env python3
"""
YT GOAT — Zero-Quota YouTube SEO Research & Metadata Auditor
Uses YouTube Search Autocomplete + strict YouTube metadata validators.
"""
import argparse
import json
import re
import string
from pathlib import Path
import requests

SUGGEST_URL = "https://suggestqueries.google.com/complete/search"


def fetch_suggestions(query: str, lang: str = "en", country: str = "US") -> list:
    r = requests.get(
        SUGGEST_URL,
        params={"client": "firefox", "ds": "yt", "hl": lang, "gl": country, "q": query},
        timeout=15,
    )
    r.raise_for_status()
    data = r.json()
    return data[1] if isinstance(data, list) and len(data) > 1 else []


def cmd_suggest(args):
    seen = []
    def add(items):
        for it in items:
            if it not in seen:
                seen.append(it)

    add(fetch_suggestions(args.query, args.lang, args.country))
    if args.expand:
        for ch in string.ascii_lowercase[:10]:
            add(fetch_suggestions(f"{args.query} {ch}", args.lang, args.country))
    print(json.dumps({"query": args.query, "lang": args.lang, "country": args.country, "count": len(seen), "suggestions": seen}, indent=2, ensure_ascii=False))


def cmd_audit_text(args):
    title = args.title.strip()
    desc = Path(args.desc_file).read_text(encoding="utf-8") if args.desc_file else (args.desc or "")
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]

    issues = []
    score = 100

    if len(title) > 100:
        issues.append(f"Title exceeds YouTube 100-char hard limit ({len(title)} chars).")
        score -= 25
    elif len(title) > 70:
        issues.append(f"Title is {len(title)} chars (>70 chars may truncate on mobile).")
        score -= 5

    if args.format == "shorts" and "#shorts" not in title.lower() and "#shorts" not in desc.lower():
        issues.append("Short missing #Shorts hashtag in title or description.")
        score -= 10

    if "**" in desc or re.search(r"^#{1,3}\s+", desc, re.MULTILINE):
        issues.append("Raw Markdown (** or # heading) found in description — YouTube renders it literally.")
        score -= 15

    hashtags = re.findall(r"#[\wÀ-ÿ]+", desc)
    if len(hashtags) > 15:
        issues.append(f"Too many hashtags ({len(hashtags)} > 15): YouTube ignores all hashtags above 15.")
        score -= 15
    elif len(hashtags) == 0:
        issues.append("No hashtags found in description (recommended: 3–5 focused hashtags).")
        score -= 5

    tags_chars = sum(len(t) for t in tags) + max(0, len(tags) - 1)
    if tags_chars > 500:
        issues.append(f"Tags exceed YouTube 500-char total limit ({tags_chars} chars).")
        score -= 20

    # Check chapters if timestamps exist
    timestamps = re.findall(r"^\d{1,2}:\d{2}(?::\d{2})?", desc, re.MULTILINE)
    if timestamps and not timestamps[0].startswith(("0:00", "00:00")):
        issues.append("Chapters detected, but first timestamp does not start at 00:00.")
        score -= 10

    print(json.dumps({
        "score": max(0, score),
        "titleChars": len(title),
        "descChars": len(desc),
        "hashtagsCount": len(hashtags),
        "tagsChars": tags_chars,
        "chaptersCount": len(timestamps),
        "issues": issues,
    }, indent=2, ensure_ascii=False))


def cmd_clean_desc(args):
    raw = Path(args.desc_file).read_text(encoding="utf-8")
    cleaned = raw.replace("**", "")
    cleaned = re.sub(r"^#{1,3}\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if args.out:
        Path(args.out).write_text(cleaned + "\n", encoding="utf-8")
        print(f"Cleaned description written to {args.out}")
    else:
        print(cleaned)


def main():
    p = argparse.ArgumentParser(description="YT GOAT SEO Keyword Research & Metadata Auditor")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("suggest")
    s.add_argument("--query", required=True)
    s.add_argument("--lang", default="en")
    s.add_argument("--country", default="US")
    s.add_argument("--expand", action="store_true")
    s.set_defaults(func=cmd_suggest)

    s = sub.add_parser("audit-text")
    s.add_argument("--title", required=True)
    s.add_argument("--desc", default="")
    s.add_argument("--desc-file", default="")
    s.add_argument("--tags", default="")
    s.add_argument("--format", choices=["longform", "shorts"], default="longform")
    s.set_defaults(func=cmd_audit_text)

    s = sub.add_parser("clean-desc")
    s.add_argument("--desc-file", required=True)
    s.add_argument("--out", default="")
    s.set_defaults(func=cmd_clean_desc)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
