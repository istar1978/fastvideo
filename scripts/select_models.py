#!/usr/bin/env python3
"""Read env.json + optional manifest -> deploy-plan.json. NEVER mutates the system."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import DATA_DIR, log, read_json, write_json_atomic
from lib.models import decide


def installed_models(env: dict) -> set[str]:
    """Read `tela doctor --json` data captured by detect_env and map to model ids."""
    health = env.get("tela_health") or {}
    models = health.get("models") or {}
    found: set[str] = set()
    for c in models.get("checkpoints", []) or []:
        name = str(c.get("name", "")).lower()
        if "h3" in name:
            found.add("minimax_h3_int4")
        if "ideogram" in name:
            found.add("ideogram_46_int8")
    for enc in models.get("text_encoders", []) or []:
        if "qwen3vl" in str(enc).lower():
            found.add("_qwen3vl_encoder")
    return found


def infer_tasks(manifest: dict | None, explicit: str | None) -> list[str]:
    if explicit:
        return [t.strip() for t in explicit.split(",") if t.strip()]
    if not manifest:
        return ["t2i", "t2v", "upscale"]
    tasks = ["t2v"]
    if manifest.get("ip_assets"):
        tasks.append("t2i")  # character / prop / scene sheets
    tasks.append("upscale")
    audio = manifest.get("audio") or {}
    if audio.get("music") or audio.get("voice"):
        tasks.append("music" if audio.get("music") else "dub-audio")
    text = " ".join(
        (s.get("prompt", "") + s.get("recipe", "")) for s in manifest.get("shots", [])
    ).lower()
    if "4k" in text or "超分" in text or "upscale" in text:
        if "upscale" not in tasks:
            tasks.append("upscale")
    return tasks


def build_commands(plan: dict, env: dict) -> list[str]:
    cmds: list[str] = []
    target = plan.get("target", "local")
    for it in plan.get("items", []):
        if it.get("already_installed"):
            cmds.append(f"# [{it['task']}] {it['model_id']} 本机已安装，跳过下载")
            continue
        src = it["source_url"]
        path = it["target_path"]
        cmds.append(f"# [{it['task']}] {it['model_id']} ~{it['approx_download_gb']}GB "
                    f"({it['quant']}) {it['license']}")
        cmds.append(f"#   目标: {path}")
        if "huggingface.co" in src:
            root = "$COMFYUI_MODELS" if it["engine"] == "comfyui" else "$TELA_MODELS"
            owner_repo = "/".join(src.rstrip("/").split("/")[-2:])
            cmds.append(f"huggingface-cli download {owner_repo} "
                        f"--local-dir {root}   # 先在模型卡确认精确文件名")
        else:
            cmds.append(f"#   源: {src}  (按文档安装，不覆盖已有文件)")
        for w in it.get("warnings", []):
            cmds.append(f"#   ! {w}")
        for n in it.get("nodes", []):
            cmds.append(f"#   ComfyUI 节点包: {n}")
        cmds.append("")
    if target == "remote":
        cmds.append("# 远端执行：先 ssh 登录后运行；本脚本不会自动下载。")
    return cmds


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio read-only model selection (recommend mode)")
    ap.add_argument("--env", default=str(DATA_DIR / "env.json"))
    ap.add_argument("--manifest")
    ap.add_argument("--tasks", help="comma-separated task ids; overrides manifest inference")
    ap.add_argument("--commercial", action="store_true", dest="commercial", default=None)
    ap.add_argument("--non-commercial", action="store_false", dest="commercial")
    ap.add_argument("--target", choices=["local", "remote"], default="local")
    ap.add_argument("--out", default=str(DATA_DIR / "deploy-plan.json"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    env = read_json(args.env, {}) or {}
    if not env:
        log(f"[select] no env at {args.env}; run detect_env.py first")
        return 2
    manifest = read_json(args.manifest) if args.manifest else None
    commercial = args.commercial
    if commercial is None:
        commercial = bool(manifest.get("commercial")) if manifest else False

    gpu = env.get("gpu") or {}
    plan = decide(
        vram_gb=gpu.get("vram_gb"),
        cuda=env.get("cuda"),
        sm=gpu.get("sm"),
        disk_free_gb=env.get("disk_free_gb"),
        commercial=commercial,
        tasks=infer_tasks(manifest, args.tasks),
    )
    plan["target"] = args.target
    found = installed_models(env)
    for it in plan["items"]:
        if it["model_id"] in found:
            it["already_installed"] = True
            it["approx_download_gb"] = 0
            it["warnings"].append("本机已检测到该模型，无需下载")
    plan["installed_models"] = sorted(found)
    plan["total_download_gb"] = round(sum(i["approx_download_gb"] for i in plan["items"]), 1)
    plan["commands"] = build_commands(plan, env)
    if args.target == "remote" and env.get("remote"):
        plan["remote"] = env["remote"]
    write_json_atomic(args.out, plan)

    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    print("=== av-studio 模型建议（recommend，零系统改动）===")
    print(f"设备: VRAM={gpu.get('vram_gb')}GB cuda={env.get('cuda')} sm={gpu.get('sm')} "
          f"tier={plan['tier']} target={plan['target']}")
    print(f"Tela: {'可用' if plan['tela']['supported'] else '不可用 — ' + plan['tela']['reason']}")
    if plan["items"]:
        for it in plan["items"]:
            print(f"  [{it['task']:<12}] {it['engine']:<8} {it['model_id']:<22} "
                  f"~{it['approx_download_gb']}GB {it['quant']}")
            for w in it["warnings"]:
                print(f"      ! {w}")
    else:
        print("  没有可推荐项")
    print(f"总计约 {plan['total_download_gb']}GB；磁盘可行性: {plan['disk_feasible']}")
    for b in plan.get("blockers", []):
        print(f"  BLOCK: {b}")
    print(f"verdict={plan['verdict']}  plan={args.out}")
    print("提示: 真正下载/安装需 deploy.py --apply --confirm <token>。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
