#!/usr/bin/env python3
"""Import a Tela storyboard.json (+ optional shotmeta.json) into manifest.shots.

Infers ip_refs by matching ip-lock anchor_phrase substrings in each prompt.
Keeps storyboard.json minimal (prompt/seconds/seed/chain) for Tela; rich fields
(action/start_state/end_state/recipe) live in shotmeta.json and are merged here.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import read_json, write_json_atomic


def norm(s: str) -> str:
    return " ".join((s or "").lower().split())


def main() -> int:
    ap = argparse.ArgumentParser(description="import storyboard into manifest shots")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--replace", action="store_true", help="replace existing manifest shots")
    args = ap.parse_args()

    root = Path(args.dir).resolve()
    manifest = read_json(root / "manifest.json", {}) or {}
    storyboard = read_json(root / "storyboard.json", {}) or {}
    shotmeta = read_json(root / "shotmeta.json", {}) or {}
    ip_lock = read_json(root / "ip-lock.json", {}) or {}
    assets = ip_lock.get("assets", {}) or {}

    sb_shots = storyboard.get("shots", []) or []
    if not sb_shots:
        print("error: storyboard.json has no shots", file=sys.stderr)
        return 2
    meta_shots = shotmeta.get("shots", []) or []

    shots = []
    for i, s in enumerate(sb_shots):
        prompt = s.get("prompt", "")
        np = norm(prompt)
        refs = [aid for aid, a in assets.items()
                if norm(a.get("anchor_phrase", "")) and norm(a.get("anchor_phrase", "")) in np]
        meta = meta_shots[i] if i < len(meta_shots) else {}
        shots.append({
            "id": meta.get("id") or s.get("id") or f"s{i + 1:03d}",
            "duration_sec": float(s.get("seconds", meta.get("duration_sec", 5))),
            "ip_refs": meta.get("ip_refs") or refs,
            "style_id": manifest.get("style_id"),
            "recipe": meta.get("recipe", ""),
            "prompt": prompt,
            "engine_hint": meta.get("engine_hint", "tela"),
            "status": meta.get("status", "planned"),
            "action": meta.get("action", ""),
            "start_state": meta.get("start_state", ""),
            "end_state": meta.get("end_state", ""),
            "negative": meta.get("negative", ""),
            "chain": bool(s.get("chain", meta.get("chain", False))),
            "reanchor": bool(meta.get("reanchor", False)),
        })

    if manifest.get("shots") and not args.replace:
        print(f"[import] manifest already has {len(manifest['shots'])} shots; use --replace to overwrite")
        return 2
    manifest["shots"] = shots
    write_json_atomic(root / "manifest.json", manifest)

    with (root / "shot-list.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "duration_sec", "in", "out", "ip_refs", "style_id",
                    "recipe", "engine_hint", "prompt", "status"])
        for s in shots:
            w.writerow([s["id"], s["duration_sec"], "", "", "|".join(s["ip_refs"]),
                        s["style_id"], s["recipe"], s["engine_hint"], s["prompt"], s["status"]])

    print(f"[import] {len(shots)} shots imported into manifest.json (total {sum(x['duration_sec'] for x in shots)}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
