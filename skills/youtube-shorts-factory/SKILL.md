---
name: youtube-shorts-factory
description: Repurpose Longform videos into vertical 9:16 YouTube Shorts with FFmpeg (smart crop or blurred background, -14 LUFS audio), extract best thumbnail candidate frames, and manage transcripts/subtitles and Shorts Related Video conversion funnels.
---

# YouTube Shorts Factory & Media Repurposing

Use this skill to turn Longform videos into high-retention vertical Shorts, score candidate thumbnail frames, and prepare caption/transcript assets (`scripts/yt_shorts_factory.py`).

## Prerequisites

- `ffmpeg` and `ffprobe` installed locally.
- Optional: `yt-dlp` for transcript/caption downloads and `Pillow` / `opencv-python-headless` for automated thumbnail frame scoring.

## Core Workflows

1. **Cut a Vertical `9:16` Short (`1080x1920`) from a Longform Video:**
   - **Center crop mode** (clean vertical framing):
     ```bash
     python3 scripts/yt_shorts_factory.py cut-short --input longform.mp4 --start 00:00:35 --duration 38 --mode crop --output short_01.mp4
     ```
   - **Blur-pad mode** (preserves full 16:9 frame — ideal for music videos, lyrics, slides, animations):
     ```bash
     python3 scripts/yt_shorts_factory.py cut-short --input longform.mp4 --start 00:00:35 --duration 38 --mode blurpad --output short_01.mp4
     ```
   - Automatically normalizes audio to YouTube's `-14 LUFS` target (`loudnorm`) and encodes `H.264 + AAC` (`yuv420p`, `faststart`).
2. **Extract & Rank Candidate Thumbnail Frames:**
   ```bash
   python3 scripts/yt_shorts_factory.py extract-frames --input longform.mp4 --count 8 --out-dir ./thumbs
   ```
   Extracts evenly spaced frames (skipping black/fade frames) and scores them for brightness, contrast, and sharpness so you pick the cleanest base frame.
3. **Shorts-to-Longform Funnel Best Practices:**
   - Aim for **20–45 seconds** starting immediately on the musical/verbal hook (no silent fade-ins).
   - Schedule **2 Shorts per Longform** at `+24h` and `+72h` after the Longform release.
   - Set Shorts to **Not Made for Kids** when channel policy permits so the **Related Video** link button stays unlocked and drives viewers directly to the full Longform video.
   - Always ask for explicit user approval before uploading or scheduling generated Shorts.
