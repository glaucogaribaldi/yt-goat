#!/usr/bin/env python3
"""
YT GOAT — Shorts Factory & Thumbnail Frame Extractor
Local FFmpeg pipeline: converts 16:9 Longform into vertical 9:16 Shorts (-14 LUFS) and extracts candidate thumbnail frames.
"""
import argparse
import json
import subprocess
from pathlib import Path


def run(cmd: list):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr[-800:]}")
    return res.stdout


def probe_duration(path: str) -> float:
    out = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ]).strip()
    return float(out)


def cmd_cut_short(args):
    if args.mode == "crop":
        vf = "scale=-2:1920,crop=1080:1920,setsar=1"
    else:
        vf = (
            "split=2[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:6[bgb];"
            "[fg]scale=1080:-2:force_original_aspect_ratio=decrease[fgs];"
            "[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1"
        )
    cmd = [
        "ffmpeg", "-y",
        "-ss", args.start,
        "-i", args.input,
        "-t", str(args.duration),
        "-vf", vf,
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        args.output,
    ]
    run(cmd)
    print(json.dumps({"ok": True, "mode": args.mode, "output": args.output, "duration": args.duration}))


def cmd_extract_frames(args):
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = probe_duration(args.input)
    margin = min(5.0, dur * 0.08)
    span = max(1.0, dur - 2 * margin)
    frames = []
    for i in range(args.count):
        ts = margin + (span * i / max(1, args.count - 1))
        out_file = out_dir / f"frame_{i+1:02d}_{int(ts)}s.jpg"
        run(["ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", args.input, "-frames:v", "1", "-q:v", "2", str(out_file)])
        frames.append({"file": str(out_file), "timestampSec": round(ts, 2), "sizeBytes": out_file.stat().st_size})
    # Larger JPEG size at fixed quality correlates strongly with visual detail/sharpness
    frames.sort(key=lambda x: x["sizeBytes"], reverse=True)
    print(json.dumps({"durationSec": round(dur, 2), "rankedFrames": frames}, indent=2))


def main():
    p = argparse.ArgumentParser(description="YT GOAT FFmpeg Shorts Factory & Thumbnail Extractor")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("cut-short")
    s.add_argument("--input", required=True)
    s.add_argument("--start", required=True, help="Start timestamp e.g. 00:00:30")
    s.add_argument("--duration", type=float, default=35.0)
    s.add_argument("--mode", choices=["crop", "blurpad"], default="blurpad")
    s.add_argument("--output", required=True)
    s.set_defaults(func=cmd_cut_short)

    s = sub.add_parser("extract-frames")
    s.add_argument("--input", required=True)
    s.add_argument("--count", type=int, default=8)
    s.add_argument("--out-dir", default="./thumbs")
    s.set_defaults(func=cmd_extract_frames)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
