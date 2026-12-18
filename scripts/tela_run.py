#!/usr/bin/env python3
"""Build (and optionally run) a `tela render` command from a project shot card.

DRY-RUN BY DEFAULT: prints the exact command. Pass --execute to actually run.
Writes provenance.jsonl only after a successful execution.
"""
from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (DATA_DIR, append_jsonl, ip_consistency_errors, log,
                        now_iso, read_json, run, sha256_text, validate_schema)


def frames_for(duration_sec: float, fps: int) -> int:
    n = max(1, round((duration_sec * fps - 1) / 4))
    return 4 * n + 1


def build_command(project: Path, shot: dict, manifest: dict, style: dict,
                  ip_lock: dict, args) -> tuple[list[str], list[str]]:
    warnings: list[str] = []
    suffix = (style.get("prompt_suffix") or "").strip()
    prompt = (shot.get("prompt") or "").strip()
    if suffix and suffix.lower() not in prompt.lower():
        prompt = f"{prompt}, {suffix}".strip(", ")
    if args.prompt_file:
        pf = project / args.prompt_file
        pf.write_text(prompt, encoding="utf-8")
        prompt_arg = f"@{pf}"
    else:
        prompt_arg = prompt

    cmd: list[str] = ["tela", "render"]

    if args.upscaler:
        cmd += ["-i", str(args.input), "--upscaler", args.upscaler]
    else:
        if args.checkpoint:
            cmd += ["--checkpoint", args.checkpoint]
        elif args.preset:
            cmd += ["--preset", args.preset]
        cmd += ["--prompt", prompt_arg]

        # IP refs -> --ref / --lora, seed from first asset
        seed = None
        for ref in shot.get("ip_refs", []):
            a = (ip_lock.get("assets") or {}).get(ref)
            if not a:
                warnings.append(f"shot references unregistered IP '{ref}'")
                continue
            if seed is None and isinstance(a.get("seed"), int):
                seed = a["seed"]
            for f in a.get("ref_files") or []:
                fp = f.get("path") if isinstance(f, dict) else f
                if fp and (project / fp).exists():
                    cmd += ["--ref", str(project / fp)]
                elif fp:
                    warnings.append(f"ref file missing: {fp}")
            if a.get("lora"):
                cmd += ["--lora", str(a["lora"])]

        cmd += ["--seed", str(seed if seed is not None else 0)]
        frames = 1 if args.still else frames_for(float(shot.get("duration_sec", 5)),
                                                   int(manifest.get("fps", 24)))
        cmd += ["--size", args.size or manifest.get("resolution", "1024x1024"),
                "--frames", str(frames)]
        for q in args.quant or []:
            cmd += ["--quant", q]
        if args.spark:
            cmd += ["--spark", "on"]
        if args.vram_budget:
            cmd += ["--vram-budget", args.vram_budget]
        if args.audio:
            cmd += ["--audio", args.audio]

    out = args.out or (
        f"renders/{shot.get('id', 'out')}.png" if args.still
        else f"renders/{shot.get('id', 'out')}.mp4"
    )
    cmd += ["-o", str(project / out)]
    if args.extra:
        cmd += shlex.split(args.extra)
    return cmd, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio Tela shot runner (dry-run by default)")
    ap.add_argument("--project", required=True)
    ap.add_argument("--shot", help="shot id from manifest (required unless --upscaler with --input)")
    ap.add_argument("--checkpoint")
    ap.add_argument("--preset")
    ap.add_argument("--size")
    ap.add_argument("--upscaler", help="e.g. relayvsr, seedvr2-7b, relayvsr-x4")
    ap.add_argument("--input", help="input media for --upscaler")
    ap.add_argument("--still", action="store_true", help="frames=1, png output")
    ap.add_argument("--prompt-file", help="write prompt to this project-relative file and use @file")
    ap.add_argument("--audio")
    ap.add_argument("--quant", action="append", help="repeatable, e.g. --quant dit=int8")
    ap.add_argument("--vram-budget")
    ap.add_argument("--spark", action="store_true")
    ap.add_argument("--extra", help="extra raw flags, e.g. '--steps 12 --sampler euler'")
    ap.add_argument("--out")
    ap.add_argument("--execute", action="store_true", help="actually run tela (default: dry-run)")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    manifest = read_json(project / "manifest.json")
    ip_lock = read_json(project / "ip-lock.json") or {"assets": {}}
    style = read_json(project / "style.json") or {}
    if manifest is None:
        log("[tela_run] missing manifest.json")
        return 2

    shot = None
    if args.shot:
        for s in manifest.get("shots", []):
            if s.get("id") == args.shot:
                shot = s
                break
        if shot is None:
            log(f"[tela_run] shot '{args.shot}' not found")
            return 2
    else:
        shot = {"id": "upscale", "prompt": "", "ip_refs": [], "duration_sec": 0}

    errs = validate_schema(manifest, "manifest") + ip_consistency_errors(manifest, ip_lock)
    if errs:
        log("[tela_run] project invalid; fix these first:")
        for e in errs:
            log(f"  - {e}")
        return 2

    cmd, warnings = build_command(project, shot, manifest, style, ip_lock, args)
    printable = " ".join(shlex.quote(str(c)) for c in cmd)
    print("=== tela render 命令 ===")
    print(printable)
    for w in warnings:
        print(f"WARN: {w}")
    if not args.execute:
        print("\n[dry-run] 未执行。加 --execute 真正运行。")
        return 0

    r = run(cmd, timeout=60 * 60 * 6, check=False)
    print(r["out"])
    if r["err"]:
        print(r["err"], file=sys.stderr)
    if r["ok"]:
        used_seed = 0
        for ref in shot.get("ip_refs", []):
            a = (ip_lock.get("assets") or {}).get(ref) or {}
            if isinstance(a.get("seed"), int):
                used_seed = a["seed"]
                break
        append_jsonl(DATA_DIR / "provenance.jsonl", {
            "ts": now_iso(), "shot_id": shot.get("id"), "engine": "tela",
            "model": args.checkpoint or args.preset or args.upscaler or "default",
            "seed": used_seed, "prompt_sha256": sha256_text(shot.get("prompt", "")),
            "refs": shot.get("ip_refs", []), "manifest_id": manifest.get("id"),
            "cmd": printable,
        })
        print("[tela_run] 完成，已写 provenance")
        return 0
    log(f"[tela_run] tela failed rc={r['rc']}")
    return r["rc"]


if __name__ == "__main__":
    raise SystemExit(main())
