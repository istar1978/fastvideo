#!/usr/bin/env python3
"""Project manifest / shot list / IP lockfile / style bible management.

All writes are scoped to the project directory the user passes with --dir.
Nothing here downloads or generates media.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (ASSETS_DIR, ip_consistency_errors, log, read_json,
                        validate_schema, write_json_atomic)


def _template(name: str):
    return read_json(ASSETS_DIR / "project-template" / name)


def valid_resolution(res: str) -> bool:
    """Tela requires WxH to be positive multiples of 32."""
    try:
        w, h = (int(x) for x in str(res).lower().split("x"))
        return w > 0 and h > 0 and w % 32 == 0 and h % 32 == 0
    except (ValueError, TypeError):
        return False


def cmd_init(args) -> int:
    root = Path(args.dir).resolve()
    if not valid_resolution(args.resolution):
        log(f"[project] invalid resolution {args.resolution!r}: W and H must be positive multiples of 32")
        return 2
    if (root / "manifest.json").exists() and not args.force:
        log(f"[project] manifest already exists at {root}; use --force to overwrite")
        return 2
    root.mkdir(parents=True, exist_ok=True)

    manifest = _template("manifest.json") or {}
    manifest.update({
        "id": args.id or f"proj_{args.logline[:12].replace(' ', '_')}",
        "logline": args.logline,
        "duration_sec": args.duration,
        "aspect": args.aspect,
        "resolution": args.resolution,
        "fps": args.fps,
        "language": args.language,
        "commercial": args.commercial,
        "style_id": args.style_id,
        "shots": [],
        "ip_assets": [],
        "audio": {"music": None, "voice": None, "sfx": [], "target_lufs": -14},
    })
    write_json_atomic(root / "manifest.json", manifest)
    write_json_atomic(root / "ip-lock.json", _template("ip-lock.json") or {"schema_version": "1.0", "assets": {}})

    style = _template("style.json") or {}
    style.update({"id": args.style_id, "name": args.style_name, "prompt_suffix": ""})
    write_json_atomic(root / "style.json", style)

    bible_src = ASSETS_DIR / "project-template" / "style-bible.md"
    bible = bible_src.read_text(encoding="utf-8") if bible_src.exists() else "# Style Bible\n"
    (root / "style-bible.md").write_text(
        bible.replace("{style_id}", args.style_id).replace("{style_name}", args.style_name),
        encoding="utf-8",
    )

    csv_path = root / "shot-list.csv"
    if not csv_path.exists() or args.force:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "duration_sec", "in", "out", "ip_refs", "style_id",
                        "recipe", "engine_hint", "prompt", "status"])
    (root / "renders").mkdir(exist_ok=True)
    (root / "assets" / "refs").mkdir(parents=True, exist_ok=True)
    print(f"[project] initialized {root}")
    print(f"  manifest={root / 'manifest.json'}")
    print(f"  ip-lock={root / 'ip-lock.json'}  style={root / 'style.json'}")
    return 0


def _load(root: Path) -> tuple[dict, dict, dict]:
    m = read_json(root / "manifest.json")
    ip = read_json(root / "ip-lock.json")
    st = read_json(root / "style.json")
    if m is None or ip is None:
        raise FileNotFoundError("manifest.json / ip-lock.json missing; run init first")
    return m, ip, st or {}


def cmd_validate(args) -> int:
    root = Path(args.dir).resolve()
    m, ip, st = _load(root)
    errs: list[str] = []
    if not valid_resolution(m.get("resolution", "")):
        errs.append(f"resolution {m.get('resolution')!r}: W and H must be positive multiples of 32")
    for label, doc, kind in (("manifest", m, "manifest"), ("ip-lock", ip, "ip-lock"),
                             ("style", st, "style")):
        for e in validate_schema(doc, kind):
            errs.append(f"{label}: {e}")
    errs += [f"ip: {e}" for e in ip_consistency_errors(m, ip, strict_anchor=args.strict_anchor)]
    if errs:
        print("[project] INVALID")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(f"[project] OK — {len(m.get('shots', []))} shots, "
          f"{len(ip.get('assets', {}))} IP assets, style={m.get('style_id')}")
    return 0


def cmd_add_asset(args) -> int:
    root = Path(args.dir).resolve()
    m, ip, _ = _load(root)
    kind = args.kind
    if kind not in ("character", "prop", "scene"):
        log("[project] --kind must be character|prop|scene")
        return 2
    entry = {
        "kind": kind,
        "anchor_phrase": args.anchor,
        "seed": args.seed,
        "lora": args.lora,
        "ref_files": [{"path": p, "sha256": ""} for p in (args.ref or [])],
        "negative_anchor": args.negative or "",
    }
    ip.setdefault("assets", {})[args.id] = entry
    m.setdefault("ip_assets", [])
    if not any(a.get("id") == args.id for a in m["ip_assets"]):
        m["ip_assets"].append({
            "id": args.id, "kind": kind, "name": args.name or args.id,
            "anchor_phrase": args.anchor, "seed": args.seed, "lora": args.lora,
            "ref_files": [r["path"] for r in entry["ref_files"]],
        })
    write_json_atomic(root / "ip-lock.json", ip)
    write_json_atomic(root / "manifest.json", m)
    print(f"[project] asset '{args.id}' ({kind}) written to ip-lock.json + manifest.json")
    return 0


def cmd_add_shot(args) -> int:
    root = Path(args.dir).resolve()
    m, ip, _ = _load(root)
    shot = {
        "id": args.id,
        "duration_sec": args.duration,
        "ip_refs": [r.strip() for r in (args.ip_refs or "").split(",") if r.strip()],
        "style_id": args.style_id or m.get("style_id"),
        "recipe": args.recipe or "",
        "prompt": args.prompt,
        "engine_hint": args.engine or "auto",
        "status": "planned",
        "action": args.action or "",
        "start_state": args.start_state or "",
        "end_state": args.end_state or "",
        "negative": args.negative or "",
        "chain": bool(args.chain),
        "reanchor": bool(args.reanchor),
        "prev_shot": args.prev_shot or None,
        "transition": args.transition or "cut",
        "scene": args.scene or None,
        "time_of_day": args.time_of_day or None,
    }
    if args.character_states:
        try:
            shot["character_states"] = json.loads(args.character_states)
        except json.JSONDecodeError:
            log("[project] --character-states is not valid JSON")
            return 2
    if args.prop_states:
        try:
            shot["prop_states"] = json.loads(args.prop_states)
        except json.JSONDecodeError:
            log("[project] --prop-states is not valid JSON")
            return 2
    m.setdefault("shots", []).append(shot)
    write_json_atomic(root / "manifest.json", m)
    with (root / "shot-list.csv").open("a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([shot["id"], shot["duration_sec"], "", "",
                                "|".join(shot["ip_refs"]), shot["style_id"],
                                shot["recipe"], shot["engine_hint"], shot["prompt"], "planned"])
    print(f"[project] shot '{args.id}' added ({len(m['shots'])} total)")
    return 0


def cmd_update_style(args) -> int:
    root = Path(args.dir).resolve()
    m, _, st = _load(root)
    st.update({"id": args.id or st.get("id", "style_001"),
               "name": args.name or st.get("name", ""),
               "prompt_suffix": args.suffix or st.get("prompt_suffix", ""),
               "negative": args.negative or st.get("negative", ""),
               "style_lock_negative": getattr(args, "style_lock_negative", None) or st.get("style_lock_negative", ""),
               "controlnet": args.controlnet or st.get("controlnet"),
               "lut": args.lut or st.get("lut")})
    write_json_atomic(root / "style.json", st)
    m["style_id"] = st["id"]
    for s in m.get("shots", []):
        s["style_id"] = st["id"]
    write_json_atomic(root / "manifest.json", m)
    print(f"[project] style '{st['id']}' updated and propagated to all shots")
    return 0


def cmd_status(args) -> int:
    root = Path(args.dir).resolve()
    m, ip, st = _load(root)
    print(f"项目: {m.get('id')} — {m.get('logline')}")
    print(f"时长: {m.get('duration_sec')}s  {m.get('resolution')} @ {m.get('fps')}fps  "
          f"语言={m.get('language')} 商用={m.get('commercial')}")
    print(f"镜头: {len(m.get('shots', []))}  IP 资产: {len(ip.get('assets', {}))}  "
          f"风格: {m.get('style_id')} ({st.get('name', '')})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio project data management")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--dir", required=True)
    p.add_argument("--logline", required=True)
    p.add_argument("--id")
    p.add_argument("--duration", type=float, default=30)
    p.add_argument("--aspect", default="16:9")
    p.add_argument("--resolution", default="1920x1080")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--language", default="zh")
    p.add_argument("--commercial", action="store_true")
    p.add_argument("--style-id", default="style_001")
    p.add_argument("--style-name", default="默认风格")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("validate")
    p.add_argument("--dir", required=True)
    p.add_argument("--strict-anchor", action="store_true")
    p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("add-asset")
    p.add_argument("--dir", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--kind", required=True, choices=["character", "prop", "scene"])
    p.add_argument("--anchor", required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--name")
    p.add_argument("--lora")
    p.add_argument("--negative")
    p.add_argument("--ref", action="append")
    p.set_defaults(fn=cmd_add_asset)

    p = sub.add_parser("add-shot")
    p.add_argument("--dir", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--prompt", default="")
    p.add_argument("--duration", type=float, default=5)
    p.add_argument("--ip-refs", default="")
    p.add_argument("--recipe", default="")
    p.add_argument("--engine")
    p.add_argument("--style-id")
    p.add_argument("--action", default="")
    p.add_argument("--start-state", default="")
    p.add_argument("--end-state", default="")
    p.add_argument("--negative", default="")
    p.add_argument("--chain", action="store_true")
    p.add_argument("--reanchor", action="store_true")
    p.add_argument("--prev-shot", help="previous shot id for continuity chain")
    p.add_argument("--transition", default="cut",
                    help="cut/dissolve/fade/wipe/match/smash/jump")
    p.add_argument("--scene", help="scene id (ip-lock kind=scene asset)")
    p.add_argument("--time-of-day", help="lighting: dawn/morning/noon/afternoon/dusk/evening/night/golden-hour/blue-hour/overcast/interior-neutral/artificial")
    p.add_argument("--character-states", help="JSON: {char_id: {emotion,pose,position,clothing}}")
    p.add_argument("--prop-states", help="JSON: {prop_id: state_string}")
    p.set_defaults(fn=cmd_add_shot)

    p = sub.add_parser("update-style")
    p.add_argument("--dir", required=True)
    p.add_argument("--id")
    p.add_argument("--name")
    p.add_argument("--suffix")
    p.add_argument("--negative")
    p.add_argument("--style-lock-negative")
    p.add_argument("--controlnet")
    p.add_argument("--lut")
    p.set_defaults(fn=cmd_update_style)

    p = sub.add_parser("status")
    p.add_argument("--dir", required=True)
    p.set_defaults(fn=cmd_status)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
