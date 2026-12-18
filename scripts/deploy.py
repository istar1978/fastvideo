#!/usr/bin/env python3
"""av-studio deployer.

Default: preflight + print commands, ZERO system changes.
--apply: explicit --confirm token required. SSH uses BatchMode only; if no
usable key is available, it stops at transport and says so — never claims success.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (DATA_DIR, SKILL_ROOT, log, read_json, run,
                        validate_schema, write_json_atomic)
from lib.remote import Remote


def confirm_token(plan: dict) -> str:
    return hashlib.sha256(
        json.dumps(plan, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:12]


def preflight(plan: dict, args) -> list[str]:
    problems: list[str] = []
    errs = validate_schema(plan, "deploy-plan")
    problems += [f"plan: {e}" for e in errs]
    if plan.get("verdict") == "blocked":
        problems += [f"blocker: {b}" for b in plan.get("blockers", [])]
    env_sum = plan.get("env_summary", {}) or {}
    disk = env_sum.get("disk_free_gb")
    if disk is not None and disk < float(plan.get("total_download_gb", 0)) * 1.5:
        problems.append(f"disk {disk}GB < 1.5x plan")
    for it in plan.get("items", []):
        if not it.get("license_ok"):
            problems.append(f"license not ok: {it.get('model_id')}")
    if args.target == "remote":
        remote = Remote(args.remote_host, args.remote_port, args.remote_user, args.key_path)
        ok, reason = remote.auth_ok()
        if not ok:
            problems.append(f"SSH: {reason}")
    return problems


def register_local() -> dict:
    dest = Path.home() / ".claude" / "skills" / "av-studio"
    if dest.exists():
        log(f"[deploy] {dest} already exists; refresh files in place")
    r = run(["cp", "-R", str(SKILL_ROOT) + "/.", str(dest)], timeout=60)
    return {"ok": r["ok"], "dest": str(dest), "err": r["err"][:200], "rc": r["rc"]}


def register_remote(remote: Remote) -> dict:
    base = "~/.claude/skills/av-studio"
    mk = remote.run(f"mkdir -p {base}")
    if not mk["ok"]:
        return {"ok": False, "step": "mkdir", "err": mk["err"][:200]}
    # tar over ssh avoids scp -r quirks and preserves the folder name.
    cmd = (f"tar -C {str(SKILL_ROOT.parent)} -cf - {SKILL_ROOT.name} "
           f"| ssh -o BatchMode=yes -p {remote.port} {remote.target} "
           f"'tar -C ~/.claude/skills -xf -'")
    r = run(["/bin/sh", "-c", cmd], timeout=120)
    return {"ok": r["ok"], "dest": base, "err": r["err"][:200], "rc": r["rc"]}


def download_models(plan: dict, args, remote: Remote | None) -> list[dict]:
    """Download via a reachable mirror. Never overwrites (CLI resume semantics)."""
    results = []
    endpoint = {"hf-mirror": "https://hf-mirror.com", "hf": "https://huggingface.co"}.get(
        args.source, "https://hf-mirror.com")
    for it in plan.get("items", []):
        src = it.get("source_url", "")
        if "huggingface.co" not in src:
            results.append({"model": it["model_id"], "ok": False,
                            "err": "non-HF source; install manually per docs"})
            continue
        repo = "/".join(src.rstrip("/").split("/")[-2:])
        root = "$COMFYUI_MODELS" if it["engine"] == "comfyui" else "$TELA_MODELS"
        # target_path looks like "$MODELS/diffusion_models/foo.safetensors"
        tail = str(it["target_path"]).split("/MODELS/", 1)[-1]
        rel = "/".join(tail.split("/")[-2:])
        prefix = f"HF_ENDPOINT={endpoint} " if args.source == "hf-mirror" else ""
        # `hf` replaces the deprecated `huggingface-cli` in huggingface_hub >= 1.x.
        cli = "hf" if shutil.which("hf") else "huggingface-cli"
        command = (f"{prefix}{cli} download {repo} --include '{rel}' "
                   f"--local-dir {root}")
        if remote is not None:
            r = remote.run(command, timeout=60 * 60 * 6)
        else:
            r = run(["/bin/sh", "-c", command], timeout=60 * 60 * 6)
        results.append({"model": it["model_id"], "ok": r["ok"],
                        "err": r["err"][:200], "cmd": command})
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio deployer (safe by default)")
    ap.add_argument("--plan", default=str(DATA_DIR / "deploy-plan.json"))
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--confirm")
    ap.add_argument("--target", choices=["local", "remote"], default="local")
    ap.add_argument("--remote-host", default="192.168.1.19")
    ap.add_argument("--remote-port", type=int, default=22)
    ap.add_argument("--remote-user")
    ap.add_argument("--key-path")
    ap.add_argument("--download-models", action="store_true",
                    help="also download multi-GB model files (requires --apply)")
    ap.add_argument("--source", choices=["hf-mirror", "hf"], default="hf-mirror",
                    help="download mirror (default hf-mirror; huggingface.co is often blocked)")
    ap.add_argument("--install-tela", action="store_true",
                    help="run Tela official install.sh (requires --apply)")
    args = ap.parse_args()

    plan = read_json(args.plan)
    if not plan:
        log(f"[deploy] no plan at {args.plan}; run select_models.py first")
        return 2
    if plan.get("target") != args.target:
        plan["target"] = args.target  # CLI overrides; plan is still just a plan
    token = confirm_token(plan)
    problems = preflight(plan, args)

    print("=== av-studio 部署预检 ===")
    print(f"plan   : {args.plan}")
    print(f"target : {args.target}")
    print(f"confirm token: {token}")
    print(f"items  : {len(plan.get('items', []))}  total ~{plan.get('total_download_gb')}GB")
    if problems:
        print("预检不通过:")
        for p in problems:
            print(f"  - {p}")
    else:
        print("预检通过。")

    if not args.apply:
        print("\n[recommend] 未做任何改动。命令如下：")
        for c in plan.get("commands", []) or ["(select_models.py 未生成命令)"]:
            print("  " + c)
        print(f"\n真正部署: deploy.py --apply --confirm {token}"
              + (" --target remote --remote-user <user> --key-path <key>" if args.target == "remote" else ""))
        return 0

    if args.confirm != token:
        log(f"[deploy] --confirm mismatch; expected {token}")
        return 2
    if problems:
        log("[deploy] preflight failed; aborting")
        return 2

    remote = None
    if args.target == "remote":
        remote = Remote(args.remote_host, args.remote_port, args.remote_user, args.key_path)
        ok, reason = remote.auth_ok()
        if not ok:
            log(f"[deploy] SSH credentials required: {reason}")
            log("[deploy] 停在 transport，未部署、未下载。请提供 SSH 用户名与密钥路径。")
            return 2

    steps: list[dict] = []
    # bootstrap
    if args.install_tela:
        cmd = ("curl -fsSL https://raw.githubusercontent.com/sfumato-ai/tela/main/install.sh | sh")
        r = remote.run(cmd, timeout=600) if remote else run(["/bin/sh", "-c", cmd], timeout=600)
        steps.append({"step": "bootstrap/tela", "ok": r["ok"], "err": r["err"][:200]})
    if args.download_models:
        steps += download_models(plan, args, remote)
    if remote:
        steps.append({"step": "register", **register_remote(remote)})
    else:
        steps.append({"step": "register", **register_local()})

    # verify
    verify_cmd = ("python3 ~/.claude/skills/av-studio/scripts/selftest.py && "
                  "command -v tela >/dev/null && tela doctor --json || true")
    vr = remote.run(verify_cmd, timeout=120) if remote else run(
        ["python3", str(SKILL_ROOT / "scripts" / "selftest.py")], timeout=120)
    steps.append({"step": "verify", "ok": vr["ok"], "out": vr["out"][:500], "err": vr["err"][:200]})

    print("\n=== 部署结果 ===")
    for s in steps:
        print(f"  {s['step']:<20} {'OK' if s.get('ok') else 'FAIL'} {s.get('err', '')}")
    ok_all = all(s.get("ok") for s in steps)
    rollback = {
        "deployed_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).isoformat(),
        "target": args.target, "skill_dest": "~/.claude/skills/av-studio",
        "models": [i["target_path"] for i in plan.get("items", [])],
        "remove": "rm -rf ~/.claude/skills/av-studio  # 以及按需删除 models",
        "steps": steps,
    }
    write_json_atomic(DATA_DIR / "deploy-rollback.json", rollback)
    print(f"rollback 记录: {DATA_DIR / 'deploy-rollback.json'}")
    print("部署成功" if ok_all else "部署未完全成功，请检查上方 FAIL 项")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
