#!/usr/bin/env python3
"""Build (and optionally run) a `tela render` command from a project shot card.

DRY-RUN BY DEFAULT: prints the exact command. Pass --execute to actually run.
Writes provenance.jsonl only after a successful execution.

Supports the full Tela flag surface used by av-studio: LoRA/fine-tune effects,
ControlNet, Plato keys, small text encoders, LCM/knots, spark/spectral, windowed
long video, latent upscaling and the new checkpoint families.
"""
from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (DATA_DIR, append_jsonl, ip_consistency_errors, log,
                        now_iso, read_json, run, sha256_text, validate_schema)
from lib.models import lora_flag, lora_for_effect
from project import valid_resolution


def frames_for(duration_sec: float, fps: int) -> int:
    n = max(1, round((duration_sec * fps - 1) / 4))
    return 4 * n + 1


def _add_loras(cmd: list[str], args, warnings: list[str]) -> None:
    """Add explicit --lora and effect-resolved LoRAs. Effect mode follows DiT quant."""
    quant = " ".join(args.quant or [])
    for value in args.lora or []:
        cmd += ["--lora", value]
    for effect in args.lora_effect or []:
        specs = lora_for_effect(effect)
        if not specs:
            warnings.append(f"unknown LoRA effect '{effect}'")
            continue
        spec = specs[0]
        flag = lora_flag(spec["id"], quant=quant, strength=args.lora_strength)
        if flag:
            cmd += ["--lora", flag]
            if len(specs) > 1:
                warnings.append(f"effect '{effect}' matched {len(specs)} LoRAs; using {spec['id']}")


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

    # Resolve the render size once; validate Tela's 32-multiple geometry rule.
    size = args.size or manifest.get("resolution", "1024x1024")
    if not args.upscaler and not args.latent_upscaler and not valid_resolution(size):
        raise ValueError(f"invalid resolution {size!r}: W and H must be positive multiples of 32")

    do_upscale = bool(args.upscaler or args.latent_upscaler)
    if do_upscale:
        cmd += ["-i", str(args.input)]
        if args.upscaler:
            cmd += ["--upscaler", args.upscaler]
        if args.latent_upscaler:
            cmd += ["--latent-upscaler", args.latent_upscaler]
    else:
        if args.checkpoint:
            cmd += ["--checkpoint", args.checkpoint]
        elif args.preset:
            cmd += ["--preset", args.preset]
        cmd += ["--prompt", prompt_arg]

        # IP refs -> --ref (with optional modifiers), seed from first asset.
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

        for r in args.ref or []:  # e.g. 'sheet.png:0.92mp:prompt', 'clip.mp4:0.23mp:w0'
            cmd += ["--ref", r]
        _add_loras(cmd, args, warnings)

        cmd += ["--seed", str(seed if seed is not None else 0)]
        frames = 1 if args.still else frames_for(float(shot.get("duration_sec", 5)),
                                                   int(manifest.get("fps", 24)))
        cmd += ["--size", size, "--frames", str(frames)]
        for q in args.quant or []:
            cmd += ["--quant", q]
        if args.spark:
            cmd += ["--spark", "on"]
        if args.spark_topk is not None:
            cmd += ["--spark-topk", str(args.spark_topk)]
        if args.spark_warmup is not None:
            cmd += ["--spark-warmup", str(args.spark_warmup)]
        if args.step_cache:
            cmd += ["--step-cache", args.step_cache]
        if args.step_cache_thresh is not None:
            cmd += ["--step-cache-thresh", str(args.step_cache_thresh)]
        if args.spectral:
            cmd += ["--spectral", args.spectral]
        if args.encode_cache:
            cmd += ["--encode-cache", args.encode_cache]
        if args.window_frames is not None:
            cmd += ["--window-frames", str(args.window_frames)]
        if args.window_blend:
            cmd += ["--window-blend", args.window_blend]
        if args.vram_budget:
            cmd += ["--vram-budget", args.vram_budget]
        if args.ram_budget:
            cmd += ["--ram-budget", args.ram_budget]
        if args.audio:
            cmd += ["--audio", args.audio]
        if args.sampler:
            cmd += ["--sampler", args.sampler]
        if args.steps is not None:
            cmd += ["--steps", str(args.steps)]
        if args.knots:
            cmd += ["--knots", args.knots]
        if args.shift:
            cmd += ["--shift", args.shift]
        if args.guidance is not None:
            cmd += ["--guidance", str(args.guidance)]
        if args.slg is not None:
            cmd += ["--slg", str(args.slg)]
        if args.text_encoder:
            cmd += ["--text-encoder", args.text_encoder]
        if args.plato_key:
            cmd += ["--plato-key", args.plato_key]
        if args.dwd_adapter:
            cmd += ["--dwd-adapter"]
        if args.controlnet:
            cmd += ["--controlnet", args.controlnet]
        if args.control:
            cmd += ["--control", args.control]
        if args.image_vae:
            cmd += ["--image-vae", args.image_vae]
        if args.denoise is not None:
            cmd += ["--denoise", str(args.denoise)]
        if args.snapback:
            cmd += ["--snapback", args.snapback]
        if args.canvas:
            cmd += ["--canvas", str(project / args.canvas)]
        if args.mask:
            cmd += ["--mask", str(project / args.mask)]
        if args.facefix:
            cmd += ["--facefix"]
        if args.diff_diffusion:
            cmd += ["--diff-diffusion"]
        if args.from_file:
            cmd += ["--from", str(project / args.from_file)]
        if args.dub:
            cmd += ["--dub", args.dub]
        if args.offline:
            cmd += ["--offline"]

    if args.video_codec:
        cmd += ["--video-codec", args.video_codec]
    if args.metadata:
        cmd += ["--metadata", args.metadata]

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
    ap.add_argument("--shot", help="shot id from manifest (required unless upscaling with --input)")
    ap.add_argument("--checkpoint")
    ap.add_argument("--preset")
    ap.add_argument("--size")
    ap.add_argument("--upscaler", help="e.g. relayvsr, relayvsr-x4, seedvr2-7b")
    ap.add_argument("--latent-upscaler", help="e.g. upsampler.safetensors:x2 (TaoMate-RefVSR)")
    ap.add_argument("--input", help="input media for --upscaler/--latent-upscaler")
    ap.add_argument("--still", action="store_true", help="frames=1, png output")
    ap.add_argument("--prompt-file", help="write prompt to this project-relative file and use @file")
    ap.add_argument("--audio")
    ap.add_argument("--quant", action="append", help="repeatable, e.g. --quant dit=int8")
    ap.add_argument("--vram-budget")
    ap.add_argument("--ram-budget")
    ap.add_argument("--spark", action="store_true")
    ap.add_argument("--spark-topk", type=float)
    ap.add_argument("--spark-warmup", type=float)
    ap.add_argument("--step-cache", choices=["liteca", "tea"])
    ap.add_argument("--step-cache-thresh", type=float)
    ap.add_argument("--spectral", help="off | on | speed | on:0.65@0,1.0@2 ...")
    ap.add_argument("--encode-cache", help="off (or Tela-supported value)")
    ap.add_argument("--window-frames", type=int)
    ap.add_argument("--window-blend", help="average | pin | warmup:4:5")
    ap.add_argument("--lora", action="append", help="raw --lora value, repeatable")
    ap.add_argument("--lora-effect", action="append",
                    help="effect keyword (zh/en) resolved via LORA_DB, e.g. 写实 / turbo / 一致性")
    ap.add_argument("--lora-strength", type=float, help="override strength for --lora-effect")
    ap.add_argument("--ref", action="append", help="extra --ref with modifier, e.g. sheet.png:0.92mp:prompt")
    ap.add_argument("--sampler", help="euler | lcm | piflow")
    ap.add_argument("--steps", type=int)
    ap.add_argument("--knots", help="CSV knots (mutually exclusive with --steps)")
    ap.add_argument("--shift")
    ap.add_argument("--guidance", type=float)
    ap.add_argument("--slg", type=float)
    ap.add_argument("--text-encoder", help="e.g. Qwen3-VL-2B-Instruct")
    ap.add_argument("--plato-key")
    ap.add_argument("--dwd-adapter", action="store_true", help="pi-H3 decoder-free adapter")
    ap.add_argument("--controlnet")
    ap.add_argument("--control", help="image | video | off | none")
    ap.add_argument("--image-vae", help="e.g. auto")
    ap.add_argument("--denoise", type=float)
    ap.add_argument("--snapback", choices=["on", "off"])
    ap.add_argument("--canvas", help="project-relative image for inpainting/img2img")
    ap.add_argument("--mask", help="project-relative mask, e.g. mask.png:feather=20")
    ap.add_argument("--facefix", action="store_true")
    ap.add_argument("--diff-diffusion", action="store_true")
    ap.add_argument("--from-file", help="project-relative render spec for 1:1 reproduction")
    ap.add_argument("--dub", help="video | off (lossless video stream dubbing)")
    ap.add_argument("--video-codec", help="libx264 | h264_nvenc | auto")
    ap.add_argument("--metadata", choices=["embed", "sidecar", "none"])
    ap.add_argument("--offline", action="store_true", help="forbid remote model downloads")
    ap.add_argument("--extra", help="extra raw flags, e.g. '--steps 12 --sampler euler'")
    ap.add_argument("--out")
    ap.add_argument("--execute", action="store_true", help="actually run tela (default: dry-run)")
    args = ap.parse_args()

    if args.steps is not None and args.knots:
        log("[tela_run] --steps and --knots are mutually exclusive; pass only one")
        return 2
    if (args.upscaler or args.latent_upscaler) and not args.input:
        log("[tela_run] --upscaler/--latent-upscaler requires --input")
        return 2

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

    try:
        cmd, warnings = build_command(project, shot, manifest, style, ip_lock, args)
    except ValueError as e:
        log(f"[tela_run] {e}")
        return 2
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
        models = [args.checkpoint or args.preset or args.upscaler or args.latent_upscaler or "default"]
        if args.lora_effect:
            models += list(args.lora_effect)
        append_jsonl(DATA_DIR / "provenance.jsonl", {
            "ts": now_iso(), "shot_id": shot.get("id"), "engine": "tela",
            "model": models[0], "seed": used_seed,
            "prompt_sha256": sha256_text(shot.get("prompt", "")),
            "refs": shot.get("ip_refs", []), "manifest_id": manifest.get("id"),
            "lora_effects": args.lora_effect or [], "cmd": printable,
        })
        print("[tela_run] 完成，已写 provenance")
        return 0
    log(f"[tela_run] tela failed rc={r['rc']}")
    return r["rc"]


if __name__ == "__main__":
    raise SystemExit(main())
