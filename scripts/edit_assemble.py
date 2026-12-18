#!/usr/bin/env python3
"""ffmpeg timeline assembly from edit.json. DRY-RUN BY DEFAULT."""
from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import read_json, run, validate_schema


def fesc(path: str) -> str:
    """Escape a path for use inside an ffmpeg filter argument."""
    return str(path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def build(project: Path, edit: dict, style: dict) -> tuple[list[str], list[str]]:
    warns: list[str] = []
    cmd: list[str] = ["ffmpeg", "-hide_banner", "-y"]
    inputs: list[str] = []
    for t in edit.get("video_tracks", []):
        inputs += ["-i", str(project / t["clip"])]
    a_tracks = edit.get("audio_tracks", []) or []
    for t in a_tracks:
        inputs += ["-i", str(project / t["clip"])]

    chains: list[str] = []
    vlabels: list[str] = []
    for i, t in enumerate(edit.get("video_tracks", [])):
        start, end = t.get("in", 0), t.get("out", 5)
        lbl = f"v{i}"
        chains.append(f"[{i}:v]trim=start={start}:end={end},setpts=PTS-STARTPTS[{lbl}]")
        vlabels.append(lbl)

    if not vlabels:
        raise ValueError("edit.json has no video_tracks")

    # Transitions: only a single dissolve between exactly two clips is supported.
    transitions = edit.get("transitions") or []
    dissolve = [t for t in transitions if str(t.get("type", "cut")).lower() in ("dissolve", "fade", "xfade")]
    if dissolve:
        if len(vlabels) != 2:
            warns.append("dissolve with >2 clips not supported; falling back to hard cuts")
        else:
            d = float(dissolve[0].get("duration_sec", 0.5))
            first_len = float(edit["video_tracks"][0].get("out", 5)) - float(edit["video_tracks"][0].get("in", 0))
            offset = max(0.0, first_len - d)
            chains.append(f"[v0][v1]xfade=transition=fade:duration={d}:offset={offset}[vout]")
    if not any(c.endswith("[vout]") for c in chains):
        if len(vlabels) == 1:
            chains.append(f"[{vlabels[0]}]null[vout]")
        else:
            chains.append("".join(f"[{l}]" for l in vlabels) + f"concat=n={len(vlabels)}:v=1:a=0[vout]")

    # Video filters: subtitles + LUT (post only, not in generation prompt).
    vf: list[str] = []
    lut = style.get("lut")
    if lut:
        vf.append(f"lut3d=file='{fesc(project / lut)}'")
    subs = edit.get("subtitles")
    if subs and (project / subs).exists():
        vf.append(f"subtitles='{fesc(project / subs)}'")
    elif subs:
        warns.append(f"subtitle file missing: {subs}")
    if vf:
        chains.append(f"[vout]{','.join(vf)}[vfout]")
        vout = "vfout"
    else:
        vout = "vout"

    # Audio
    aout = None
    if a_tracks:
        n_video = len(edit.get("video_tracks", []))
        alabels: list[str] = []
        for j, t in enumerate(a_tracks):
            idx = n_video + j
            start, end = t.get("in", 0), t.get("out", 5)
            gain = t.get("gain_db", 0)
            lbl = f"a{j}"
            chains.append(f"[{idx}:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS,"
                          f"volume={gain}dB[{lbl}]")
            alabels.append((lbl, t))
        voice = [l for l, t in alabels if t.get("role") == "voice"]
        ducked = [l for l, t in alabels if t.get("duck_under_voice")]
        for l in ducked:
            if voice:
                chains.append(f"[{l}][{voice[0]}]sidechaincompress=threshold=0.03:"
                              f"ratio=8:attack=20:release=250[{l}d]")
                alabels = [(f"{l}d" if ll == l else ll, t) for ll, t in alabels]
            else:
                warns.append(f"duck requested for '{l}' but no voice track present")
        if len(alabels) == 1:
            chains.append(f"[{alabels[0][0]}]anull[apre]")
        else:
            chains.append("".join(f"[{l}]" for l, _ in alabels)
                          + f"concat=n={len(alabels)}:v=0:a=1[apre]")
        target = edit.get("loudness_target_lufs", -14)
        chains.append(f"[apre]loudnorm=I={target}:TP=-1.5:LRA=11[aout]")
        aout = "aout"

    cmd += inputs
    cmd += ["-filter_complex", ";".join(chains), "-map", f"[{vout}]"]
    if aout:
        cmd += ["-map", f"[{aout}]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-shortest",
            str(project / edit.get("output", "output/final.mp4"))]
    return cmd, warns


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio ffmpeg assembly (dry-run by default)")
    ap.add_argument("--project", required=True)
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    edit = read_json(project / "edit.json")
    style = read_json(project / "style.json") or {}
    if not edit:
        log("[edit] missing edit.json")
        return 2
    errs = validate_schema(edit, "edit")
    if errs:
        for e in errs:
            log(f"[edit] {e}")
        return 2

    try:
        cmd, warns = build(project, edit, style)
    except Exception as e:
        log(f"[edit] build failed: {e}")
        return 2

    print("=== ffmpeg 装配命令 ===")
    print(" ".join(shlex.quote(str(c)) for c in cmd))
    for w in warns:
        print(f"WARN: {w}")
    if not args.execute:
        print("\n[dry-run] 未执行。加 --execute 真正装配。")
        return 0
    r = run(cmd, timeout=60 * 60 * 4)
    if r["out"]:
        print(r["out"])
    if r["err"]:
        print(r["err"], file=sys.stderr)
    if r["ok"]:
        print(f"[edit] 成片: {project / edit.get('output', 'output/final.mp4')}")
        return 0
    log(f"[edit] ffmpeg failed rc={r['rc']}")
    return r["rc"]


if __name__ == "__main__":
    raise SystemExit(main())
