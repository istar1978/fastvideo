#!/usr/bin/env python3
"""Per-clip video QA: flicker, freeze, black frames, jump/seam spikes, luminance.

Uses ffmpeg to decode a small grayscale proxy via stdout (no temp files), then
analyzes frames with the Python standard library. Zero third-party deps.

Usage:
  python3 qa_video.py --input clip.mp4 [--json]
  python3 qa_video.py --input final.mp4 --seam-warn
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

W, H = 64, 36
FRAME_BYTES = W * H


def probe_duration(input_path: str) -> dict:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"duration": None}
    try:
        cp = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries",
             "format=duration:stream=width,height,r_frame_rate,codec_type",
             "-of", "json", input_path],
            capture_output=True, text=True, timeout=30, check=False)
        data = json.loads(cp.stdout or "{}")
        streams = data.get("streams", [])
        v = next((s for s in streams if s.get("codec_type") == "video"), {})
        return {
            "duration": float(data.get("format", {}).get("duration", 0) or 0),
            "width": v.get("width"), "height": v.get("height"),
            "fps": v.get("r_frame_rate"),
            "has_audio": any(s.get("codec_type") == "audio" for s in streams),
        }
    except Exception:
        return {"duration": None}


def analyze(input_path: str, sample_fps: float = 12.0) -> dict:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found in PATH")

    cmd = [ffmpeg, "-v", "error", "-i", input_path,
           "-vf", f"fps={sample_fps},scale={W}:{H},format=gray",
           "-f", "rawvideo", "-"]
    cp = subprocess.run(cmd, capture_output=True, timeout=600, check=False)
    raw = cp.stdout
    if not raw:
        raise RuntimeError(f"ffmpeg produced no frames: {cp.stderr.decode('utf-8', 'replace')[:300]}")

    n = len(raw) // FRAME_BYTES
    means: list[float] = []
    mads: list[float] = []  # mean abs diff vs previous frame
    prev = None
    for i in range(n):
        buf = raw[i * FRAME_BYTES:(i + 1) * FRAME_BYTES]
        means.append(sum(buf) / FRAME_BYTES)
        if prev is not None:
            mads.append(sum(abs(a - b) for a, b in zip(buf, prev)) / FRAME_BYTES)
        prev = buf

    d_means = [abs(means[i] - means[i - 1]) for i in range(1, n)]
    flicker_std = statistics.pstdev(d_means) if len(d_means) > 2 else 0.0
    max_jump = max(d_means) if d_means else 0.0

    # freeze: MAD below threshold for a sustained run
    freeze_thresh = 0.3
    freeze_min_frames = max(2, int(round(sample_fps * 0.5)))
    freezes = []
    run_start = None
    for i, m in enumerate(mads):
        if m < freeze_thresh:
            if run_start is None:
                run_start = i
        else:
            if run_start is not None and (i - run_start) >= freeze_min_frames:
                freezes.append({"start_s": round(run_start / sample_fps, 2),
                                "end_s": round(i / sample_fps, 2),
                                "frames": i - run_start})
            run_start = None
    if run_start is not None and (len(mads) - run_start) >= freeze_min_frames:
        freezes.append({"start_s": round(run_start / sample_fps, 2),
                        "end_s": round(len(mads) / sample_fps, 2),
                        "frames": len(mads) - run_start})

    # black frames: very low mean luminance
    black = [round(i / sample_fps, 2) for i, m in enumerate(means) if m < 8]

    # jump / seam spikes: MAD much higher than local median
    jumps = []
    if mads:
        med = statistics.median(mads) or 0.01
        for i, m in enumerate(mads):
            if m > max(6.0, med * 3.5):
                jumps.append({"at_s": round((i + 1) / sample_fps, 2), "mad": round(m, 2)})
        # keep top 8 strongest
        jumps = sorted(jumps, key=lambda x: -x["mad"])[:8]
        jumps.sort(key=lambda x: x["at_s"])

    return {
        "sampled_frames": n, "sample_fps": sample_fps,
        "luminance_mean": round(statistics.mean(means), 1) if means else 0,
        "luminance_std": round(statistics.pstdev(means), 2) if len(means) > 1 else 0,
        "flicker_std": round(flicker_std, 2),
        "max_frame_luma_jump": round(max_jump, 2),
        "motion_mad_median": round(statistics.median(mads), 2) if mads else 0,
        "motion_mad_max": round(max(mads), 2) if mads else 0,
        "freezes": freezes,
        "black_frames": black[:10],
        "black_frame_count": len(black),
        "jump_spikes": jumps,
    }


def verdict(stats: dict, seam_warn: bool) -> tuple[str, list[str]]:
    issues: list[str] = []
    if stats["flicker_std"] > 2.5:
        issues.append(f"flicker_std={stats['flicker_std']} > 2.5 — 疑似帧间闪烁")
    if stats["freezes"]:
        issues.append(f"freeze ×{len(stats['freezes'])} — 画面卡帧/静止")
    if stats["black_frame_count"] > 0:
        issues.append(f"black frames ×{stats['black_frame_count']}")
    if seam_warn and stats["jump_spikes"]:
        issues.append(f"jump spikes ×{len(stats['jump_spikes'])} — 疑似跳变/接缝（需结合时间点核对）")
    return ("warn" if issues else "ok"), issues


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio video QA (flicker/freeze/jump)")
    ap.add_argument("--input", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--sample-fps", type=float, default=12.0)
    ap.add_argument("--seam-warn", action="store_true",
                    help="treat large frame diffs as seam/jump warnings")
    args = ap.parse_args()

    if not Path(args.input).exists():
        print(f"error: input not found: {args.input}", file=sys.stderr)
        return 2
    meta = probe_duration(args.input)
    stats = analyze(args.input, args.sample_fps)
    status, issues = verdict(stats, args.seam_warn)
    result = {"input": args.input, "meta": meta, "stats": stats,
              "status": status, "issues": issues}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if status == "ok" else 1
    print("=== av-studio QA ===")
    print(f"input   : {args.input}")
    print(f"duration: {meta.get('duration')}s  {meta.get('width')}x{meta.get('height')} "
          f"fps={meta.get('fps')} audio={meta.get('has_audio')}")
    print(f"luminance: mean={stats['luminance_mean']} std={stats['luminance_std']}")
    print(f"flicker_std={stats['flicker_std']} (thresh 2.5)  max_luma_jump={stats['max_frame_luma_jump']}")
    print(f"motion mad median={stats['motion_mad_median']} max={stats['motion_mad_max']}")
    print(f"freezes={len(stats['freezes'])}  black_frames={stats['black_frame_count']}  "
          f"jump_spikes={len(stats['jump_spikes'])}")
    for f in stats["freezes"][:5]:
        print(f"  freeze {f['start_s']}s–{f['end_s']}s ({f['frames']} frames)")
    for j in stats["jump_spikes"][:5]:
        print(f"  jump @ {j['at_s']}s mad={j['mad']}")
    print(f"result  : {status.upper()}")
    for iss in issues:
        print(f"  ! {iss}")
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
