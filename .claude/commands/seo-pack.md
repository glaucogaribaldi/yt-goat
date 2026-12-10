# /seo-pack — Live Keyword Research & High-CTR Packaging Brief

Build a complete SEO & packaging kit for the video topic or ID specified in $ARGUMENTS:

1. Run live YouTube Search Autocomplete research (`python3 scripts/yt_seo_research.py suggest --query "..." --lang <lang> --country <CC> --expand`).
2. Propose:
   - 3 high-CTR title options (<= 65 chars front-loaded hook, max 100 chars)
   - Clean SEO description (zero raw `**` Markdown, primary keywords in first 2 lines, chapters if Longform, Related Video CTA if Short, 3–5 hashtags)
   - Curated YouTube tags (<= 500 chars total)
   - 2–3 Thumbnail A/B test concepts following the 3-element rule
3. Validate the final draft with `python3 scripts/yt_seo_research.py audit-text`.
4. Ask the user for explicit approval before applying any SEO changes to YouTube.
