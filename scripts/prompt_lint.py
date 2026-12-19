#!/usr/bin/env python3
"""Lint a storyboard / manifest for long-video consistency risks before rendering.

Checks: frozen style block verbatim, character anchor verbatim, shot length,
one-beat heuristic, camera-move count, negative prompt presence, start/end
state, chain re-anchor limits. stdlib only.

Usage:
  python3 prompt_lint.py --dir <project> [--json] [--max-dur 8]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import read_json

CONNECTORS = [" and then ", " then ", " after that ", " afterwards ", "，然后", "然后", "接着", "随后"]
CAMERA_WORDS = [
    "push in", "pull out", "pull back", "pan ", " tilt ", "dolly", "orbit", "crane",
    "tracking shot", "zoom ", "推镜", "拉镜", "摇镜", "环绕", "升降", "跟拍", "变焦",
]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def lint(manifest: dict, style: dict, ip_lock: dict, storyboard: dict | None,
         max_dur: float, min_dur: float, shotmeta: dict | None = None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    suffix = norm(style.get("prompt_suffix", ""))
    if not suffix:
        errors.append("style.prompt_suffix empty — freeze a style block before generating")
    if not (style.get("style_lock_negative") or style.get("negative")):
        warnings.append("style has no negative/style_lock_negative (style drift risk)")
    elif not style.get("style_lock_negative"):
        warnings.append("style.style_lock_negative missing (add rival-style bans)")

    assets = (ip_lock or {}).get("assets", {}) or {}

    meta_shots = (shotmeta or {}).get("shots", []) if shotmeta else []
    shots: list[dict] = []
    if storyboard and storyboard.get("shots"):
        for i, s in enumerate(storyboard["shots"]):
            merged = dict(s, _src="storyboard")
            if i < len(meta_shots):
                merged.update({k: v for k, v in meta_shots[i].items() if v is not None})
            merged.setdefault("id", f"m{i + 1:02d}")
            shots.append(merged)
    if not shots:
        shots = [dict(s, _src="manifest") for s in (manifest.get("shots") or [])]
    if not shots:
        warnings.append("no shots found (manifest.shots empty and no storyboard.json)")

    chain_run = 0
    for idx, s in enumerate(shots):
        sid = s.get("id") or f"#{idx + 1}"
        prompt = s.get("prompt", "") or ""
        np = norm(prompt)
        src = s.get("_src")

        # duration
        dur = s.get("duration_sec", s.get("seconds"))
        if isinstance(dur, (int, float)):
            if dur > max_dur:
                warnings.append(f"{sid}: duration {dur}s > {max_dur}s — 漂移/手部错误随时长增长；建议拆镜")
            if dur > max_dur * 1.5:
                errors.append(f"{sid}: duration {dur}s far above {max_dur}s — split the shot")
            if dur < min_dur:
                warnings.append(f"{sid}: duration {dur}s < {min_dur}s — 过短可能缺少动作完成")
        else:
            warnings.append(f"{sid}: missing duration_sec/seconds")

        # frozen style block verbatim
        if suffix and suffix not in np:
            errors.append(f"{sid}: prompt missing style block verbatim (`{style.get('prompt_suffix','')[:60]}…`)")

        # IP anchor verbatim (infer refs from anchors when ip_refs is absent)
        refs = list(s.get("ip_refs") or [])
        if not refs:
            refs = [aid for aid, a in assets.items()
                    if norm(a.get("anchor_phrase", "")) and norm(a.get("anchor_phrase", "")) in np]
        if refs:
            for r in refs:
                a = norm((assets.get(r) or {}).get("anchor_phrase", ""))
                if not a:
                    errors.append(f"{sid}: ip_ref '{r}' has empty anchor in ip-lock")
                elif a not in np:
                    errors.append(f"{sid}: prompt missing anchor phrase for '{r}'")
        else:
            warnings.append(f"{sid}: no registered asset anchor found in prompt (register IP in ip-lock)")

        # one-beat heuristic
        conn_hits = sum(1 for c in CONNECTORS if c in np)
        if conn_hits > 0:
            warnings.append(f"{sid}: sequential connectors found ({conn_hits}) — possible multi-beat shot; split it")

        # camera moves
        cam_hits = sorted({c.strip() for c in CAMERA_WORDS if c in np})
        if len(cam_hits) >= 2:
            warnings.append(f"{sid}: multiple camera moves ({', '.join(cam_hits)}) — keep one camera move per shot")

        # negative presence
        if not (s.get("negative") or style.get("negative") or style.get("style_lock_negative")):
            warnings.append(f"{sid}: no negative prompt")

        # start/end state for action shots
        recipe = (s.get("recipe") or "").lower()
        if ("action" in recipe or s.get("action")) and not (s.get("start_state") and s.get("end_state")):
            warnings.append(f"{sid}: action shot without start_state/end_state — direction ambiguity risk")

        # chain run limits
        if s.get("chain"):
            chain_run += 1
            if chain_run > 2:
                warnings.append(f"{sid}: chain run ={chain_run} (>2) — re-anchor from master at <=2")
            if chain_run > 3:
                errors.append(f"{sid}: chain run ={chain_run} (>3) — compounding drift")
        else:
            chain_run = 0
        if s.get("reanchor") and s.get("chain"):
            warnings.append(f"{sid}: both chain and reanchor set")

    return errors, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio prompt lint")
    ap.add_argument("--dir", required=True, help="project dir")
    ap.add_argument("--max-dur", type=float, default=8.0)
    ap.add_argument("--min-dur", type=float, default=3.0)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    root = Path(args.dir).resolve()
    manifest = read_json(root / "manifest.json", {}) or {}
    style = read_json(root / "style.json", {}) or {}
    ip_lock = read_json(root / "ip-lock.json", {}) or {}
    storyboard = read_json(root / "storyboard.json")
    shotmeta = read_json(root / "shotmeta.json")
    if not manifest and not storyboard:
        print(f"error: no manifest.json or storyboard.json in {root}", file=sys.stderr)
        return 2

    errors, warnings = lint(manifest, style, ip_lock, storyboard, args.max_dur, args.min_dur, shotmeta)
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings,
                          "error_count": len(errors), "warning_count": len(warnings)},
                         ensure_ascii=False, indent=2))
    else:
        print("=== Prompt Lint ===")
        print(f"project: {manifest.get('id') or root.name}  style_id={style.get('id')}")
        if errors:
            print(f"ERRORS ({len(errors)}):")
            for e in errors:
                print(f"  ERROR {e}")
        if warnings:
            print(f"WARNINGS ({len(warnings)}):")
            for w in warnings:
                print(f"  WARN  {w}")
        print("result:", "FAIL" if errors else "PASS")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
