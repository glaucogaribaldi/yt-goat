---
name: youtube-seo-packaging
description: Research live YouTube Autocomplete keywords, craft high-CTR titles, clean SEO descriptions, multi-language CTAs (IT/EN/ES/PT), chapter timestamps, tag sets, and thumbnail concepts/A-B test briefs.
---

# YouTube SEO & High-CTR Packaging

Use this skill to design discoverable, click-worthy, and policy-clean packaging for Longform videos and Shorts (`scripts/yt_seo_research.py`).

## Core Workflows

1. **Live YouTube Search Autocomplete Keyword Mining (zero API quota):**
   ```bash
   python3 scripts/yt_seo_research.py suggest --query "canzoni per bambini" --lang it --country IT --expand
   ```
   Expands `<query> a..z` and question prefixes to uncover real viewer search intent across languages (`it`, `en`, `es`, `pt`, `fr`, `de`).
2. **Audit & Score Title / Description / Tags:**
   ```bash
   python3 scripts/yt_seo_research.py audit-text --title "..." --desc-file desc.txt --format longform
   ```
   Checks character limits (Titles <= 100 chars, ideal mobile visibility <= 65 chars; Tags <= 500 chars total), detects raw Markdown `**` or broken links, validates `00:00` chapter format, and verifies CTA placement above the fold (first 150 chars).
3. **Clean & Format Descriptions:**
   - **Never leave raw Markdown `**bold**` or `# headings`** in YouTube descriptions (YouTube renders asterisks literally).
   - Put the primary keyword + viewer hook in the **first 2 lines** (visible before "Show more").
   - For Shorts: include a clear CTA pointing viewers to the **Related Video** button + watch URL + 3–5 focused hashtags (`#Shorts` + brand + 2–3 topic tags).
   - Keep **3–5 hashtags max** per video (YouTube ignores all hashtags if a video has > 15 and penalizes stuffing).

## Packaging Standards

- **Title Formula:** `[Emotional/Search Hook or Song/Topic Title] | [Clear Benefit/Series/Brand]` — never clickbait that breaks retention.
- **Thumbnail Direction (3-Element Rule):** Max 1 focal subject/face with clear emotion, max 2–4 high-contrast words (never repeating the full title), bold separation from background, legible at `168x94px` mobile size. Always prepare 2–3 A/B test concepts for YouTube's *Test & Compare*.
- **Multi-Language Discipline:** Localize idioms, CTAs, and search queries per target market (`IT`, `EN-US/UK`, `ES-LATAM/ES`, `PT-BR`) instead of literal word-for-word translation.
- **Safety Gate:** Producing SEO drafts, keyword tables, and thumbnail briefs is autonomous. Applying them to live videos requires explicit user confirmation.
