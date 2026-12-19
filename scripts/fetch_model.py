#!/usr/bin/env python3
"""Mirror-aware model downloader for av-studio.

DRY-RUN BY DEFAULT: prints the exact download command. Pass --execute to run.

Sources (measured reachable from both the local Mac and 192.168.1.19):
  hf-mirror   HF_ENDPOINT=https://hf-mirror.com + huggingface-cli  (default)
  modelscope  modelscope download --model ...
  hf          huggingface.co direct (often blocked in CN; no fallback)

Files are placed at <root>/<target>/<filename> and existing files are NEVER
overwritten. Resumable downloads are used wherever the CLI supports them.
"""
from __future__ import annotations

import argparse
import os
import shlex
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import DATA_DIR, append_jsonl, ensure_dir, log, now_iso, which
from lib.models import LORA_DB, MODEL_DB

# ModelScope repo ids where they differ from the HuggingFace repo.
MS_REPOS: dict[str, str] = {
    "minimax_h3_int4": "sfumato-ai/MiniMax-H3-INT4",
    "minimax_h3_nvfp4": "sfumato-ai/MiniMax-H3-NVFP4",
    "minimax_h3_ref2va_int8": "Comfy-Org/MiniMax-H3",
    "minimax_h3_image_int8": "Comfy-Org/MiniMax-H3-Image",
    "minimax_h3_fl2va": "Comfy-Org/MiniMax-H3",
    "ideogram_46_int8": "ideogram-ai/Ideogram-4.6-dev-Comfy",
    "ideogram_46_bf16": "ideogram-ai/Ideogram-4.6-dev-Comfy",
    "qwen3vl_32b_h3_int4": "sfumato-ai/MiniMax-H3-INT4",
    "qwen3vl_8b_h3_int8": "ideogram-ai/Ideogram-4.6-dev-Comfy",
    # Ideogram 4.6 HF repo is gated; ModelScope mirror is open (no token).
    "ideogram_46_int8": "ideogram-ai/Ideogram-4.6-dev-Comfy",
    "ideogram_46_bf16": "ideogram-ai/Ideogram-4.6-dev-Comfy",
    "flux2_vae": "ideogram-ai/Ideogram-4.6-dev-Comfy",
    "ideogram_magic_prompt": "ideogram-ai/Ideogram-4.6-dev-Comfy",
    "wan22": "Wan-AI/Wan2.2-I2V-A14B",
    "ltx25": "Lightricks/LTX-2.5",
    "flux3_klein_int8": "black-forest-labs/FLUX.3-Klein",
    "flux2_klein_4b": "black-forest-labs/FLUX.2-Klein-4B",
    "seedvr2_3b_int8": "Comfy-Org/SeedVR2",
    "ace_step_15": "Comfy-Org/ACE-Step-1.5",
}

MIRRORS = {
    "hf-mirror": "https://hf-mirror.com",
    "modelscope": "https://www.modelscope.cn",
    "hf": "https://huggingface.co",
}


def default_root() -> Path:
    for var in ("TELA_MODELS", "COMFYUI_MODELS"):
        val = os.environ.get(var)
        if val and val.lower() != "off":
            return Path(val)
    return Path.home() / ".tela" / "models"


def spec_for(model_id: str) -> dict | None:
    """Return a normalized download spec for a MODEL_DB / LORA_DB id."""
    if model_id in MODEL_DB:
        m = MODEL_DB[model_id]
        return {
            "id": model_id, "kind": "model", "repo": m["source"].rstrip("/").split("/")[-2:],
            "target": m["target"], "filename": m["filename"],
            "repo_path": m.get("repo_path"), "repo_type": m.get("repo_type"),
            "approx_gb": m.get("approx_gb"), "license": m.get("license", ""),
            "commercial": m.get("commercial", "ok"),
            "license_notes": m.get("license_notes", ""),
        }
    if model_id in LORA_DB:
        l = LORA_DB[model_id]
        src = l.get("source", "local")
        repo = None if src == "local" else src.rstrip("/").split("/")[-2:]
        return {
            "id": model_id, "kind": "lora", "repo": repo,
            "target": l["target"], "filename": l["filename"],
            "approx_gb": None, "license": "see model card", "commercial": "conditional",
            "license_notes": l.get("note", ""),
        }
    return None


def repo_for(spec: dict, source: str, override: str | None) -> str:
    if override:
        return override
    if source == "modelscope":
        mid = spec["id"]
        if mid in MS_REPOS:
            return MS_REPOS[mid]
    return "/".join(spec["repo"][-2:])


def build_command(spec: dict, source: str, root: Path, repo: str,
                  sha256: str | None) -> dict:
    """Return {argv, env, url, dest, method} — no execution."""
    # Some repos store files at a path that differs from the local target dir
    # (e.g. the tela-showcase dataset keeps Plato keys under plato-keys/keys/).
    rel = spec.get("repo_path") or f"{spec['target']}/{spec['filename']}"
    dest = root / spec["target"] / spec["filename"]
    env = dict(os.environ)
    # `huggingface-cli` is deprecated and a no-op in huggingface_hub >= 1.x;
    # prefer the new `hf` binary when both are installed.
    hf_cli = which("hf") or which("huggingface-cli")
    ms_cli = which("modelscope")

    if source in ("hf-mirror", "hf") and hf_cli:
        if source == "hf-mirror":
            env["HF_ENDPOINT"] = MIRRORS["hf-mirror"]
        argv = [hf_cli, "download", repo, "--include", rel, "--local-dir", str(root)]
        if spec.get("repo_type"):
            argv += ["--repo-type", spec["repo_type"]]
        return {"argv": argv, "env": env, "dest": dest,
                "method": f"{Path(hf_cli).name} + {source}"}

    if source == "modelscope" and ms_cli:
        argv = [ms_cli, "download", "--model", repo, "--include", rel,
                "--local_dir", str(root)]
        return {"argv": argv, "env": env, "dest": dest, "method": f"{ms_cli} + modelscope"}

    # Fallback: direct resumable curl to the mirror's resolve URL.
    if source == "modelscope":
        url = f"{MIRRORS['modelscope']}/models/{repo}/resolve/master/{rel}"
    else:
        url = f"{MIRRORS[source]}/{repo}/resolve/main/{rel}?download=true"
    argv = ["curl", "-fL", "--retry", "3", "-C", "-", "-o", str(dest), url]
    return {"argv": argv, "env": env, "dest": dest, "url": url,
            "method": "curl (resumable)"}


def probe_mirrors() -> int:
    print("=== 镜像连通性 ===")
    curl = which("curl")
    if not curl:
        print("  无 curl，跳过探测")
        return 1
    import subprocess
    required_ok = True  # huggingface.co is informational; mirrors are what matter.
    for name, url in MIRRORS.items():
        cp = subprocess.run([curl, "-s", "-o", os.devnull, "-w", "%{http_code}",
                             "--max-time", "10", url], capture_output=True, text=True)
        code = cp.stdout.strip()
        ok = code == "200"
        if name in ("hf-mirror", "modelscope"):
            required_ok = required_ok and ok
        print(f"  {name:<12} {url:<28} HTTP {code or '000'} {'OK' if ok else '(blocked)'}")
    return 0 if required_ok else 1


def discover(query: str | None = None, family: str | None = None,
             kind: str | None = None) -> int:
    """List or filter the local catalog. No gated ModelScope search API needed."""
    q = (query or "").strip().lower()
    fam = (family or "").strip().lower()

    def hit(text: str) -> bool:
        return not q or q in (text or "").lower()

    models = [(mid, m) for mid, m in MODEL_DB.items()
              if (not fam or fam == m["family"].lower())
              and hit(mid + " " + " ".join(m.get("tasks", [])) + " "
                      + m.get("license", "") + " " + " ".join(m.get("tags", [])))]
    loras = [(lid, l) for lid, l in LORA_DB.items()
             if (not kind or kind == "lora")
             and (not fam or fam == l["family"].lower())
             and hit(lid + " " + " ".join(l["effects"]) + " " + l.get("trigger", "")
                     + " " + l.get("note", "") + " " + l["family"])]
    if kind == "model":
        loras = []

    print(f"=== 目录命中: {len(models)} models + {len(loras)} LoRAs"
          f"{'  query=' + q if q else ''}{'  family=' + fam if fam else ''} ===")
    if models:
        print("MODELS")
        for mid, m in models:
            print(f"  {mid:<26} {m['engine']:<9} {m['family']:<13} "
                  f"~{m.get('approx_gb')}GB  {m.get('commercial')}")
    if loras:
        print("LORAS / 微调效果")
        for lid, l in loras:
            trig = l.get("trigger") or ""
            pair = l.get("pair") or ""
            extra = f"  trigger={trig}" if trig else ""
            extra += f"  pair={pair}" if pair else ""
            print(f"  {lid:<26} {l['family']:<9} {','.join(l['effects'])}{extra}")
    return 0 if (models or loras) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio mirror-aware model fetcher (dry-run by default)")
    ap.add_argument("--id", help="MODEL_DB / LORA_DB id (see --list)")
    ap.add_argument("--list", action="store_true", help="list available models and LoRAs")
    ap.add_argument("--search", help="filter catalog by effect keyword / trigger / id (zh+en)")
    ap.add_argument("--family", help="filter by family: h3, wan, ltx, flux, ideogram, ...")
    ap.add_argument("--kind", choices=["model", "lora"], help="only models or only LoRAs")
    ap.add_argument("--probe", action="store_true", help="probe mirror connectivity")
    ap.add_argument("--source", choices=sorted(MIRRORS), default="hf-mirror")
    ap.add_argument("--modelscope-repo", help="override ModelScope repo id (owner/name)")
    ap.add_argument("--root", default=str(default_root()), help="models root (default from $TELA_MODELS)")
    ap.add_argument("--sha256", help="verify downloaded file against this sha256")
    ap.add_argument("--force", action="store_true", help="allow overwriting an existing file")
    ap.add_argument("--execute", action="store_true", help="actually run the download")
    args = ap.parse_args()

    if args.probe:
        return probe_mirrors()
    if args.list or args.search or args.family or args.kind:
        return discover(args.search, args.family, args.kind)
    if not args.id:
        log("[fetch] --id required (or use --list / --probe)")
        return 2

    spec = spec_for(args.id)
    if not spec:
        log(f"[fetch] unknown id '{args.id}'; run --list")
        return 2
    if spec["repo"] is None:
        log(f"[fetch] '{args.id}' is a LOCAL asset (already installed / no repo). "
            f"Place {spec['filename']} in {spec['target']}/ manually.")
        return 2

    root = Path(args.root)
    repo = repo_for(spec, args.source, args.modelscope_repo)
    plan = build_command(spec, args.source, root, repo, args.sha256)
    dest = plan["dest"]
    rel = spec.get("repo_path") or f"{spec['target']}/{spec['filename']}"

    print("=== av-studio 模型下载 ===")
    print(f"  id      : {args.id}")
    print(f"  source  : {args.source}  ({plan['method']})")
    print(f"  repo    : {repo}")
    print(f"  file    : {spec['target']}/{spec['filename']}")
    print(f"  dest    : {dest}")
    print(f"  license : {spec['license']} ({spec['commercial']})")
    if spec["license_notes"]:
        print(f"  note    : {spec['license_notes']}")
    if dest.exists() and not args.force:
        print(f"\n[skip] 目标已存在，未覆盖（加 --force 才会覆盖）: {dest}")
        return 0

    printable = " ".join(shlex.quote(str(c)) for c in plan["argv"])
    if args.source == "hf-mirror":
        printable = f"HF_ENDPOINT={MIRRORS['hf-mirror']} " + printable
    print(f"\n命令:\n  {printable}")

    if not args.execute:
        print("\n[dry-run] 未下载。加 --execute 真正下载。")
        return 0

    import subprocess
    ensure_dir(dest.parent)
    cp = subprocess.run(plan["argv"], env=plan["env"], check=False)
    if cp.returncode != 0:
        log(f"[fetch] download failed rc={cp.returncode}")
        return cp.returncode
    # HF CLI preserves the repo-relative path under --local-dir. When that path
    # differs from the canonical <target>/<filename> Tela expects, relocate it.
    landed = root / rel
    if not dest.exists() and landed.exists() and landed.resolve() != dest.resolve():
        ensure_dir(dest.parent)
        shutil.move(str(landed), str(dest))
        print(f"[fetch] 已从仓库路径搬到规范位置: {dest}")
    if not dest.exists():
        log(f"[fetch] CLI returned 0 but file missing: {dest} (checked {landed})")
        return 3
    from lib.common import sha256_file
    digest = sha256_file(dest)
    if args.sha256 and digest.lower() != args.sha256.lower():
        log(f"[fetch] sha256 MISMATCH: got {digest}, expected {args.sha256}")
        return 4
    append_jsonl(DATA_DIR / "downloads.jsonl", {
        "ts": now_iso(), "id": args.id, "source": args.source, "repo": repo,
        "dest": str(dest), "bytes": dest.stat().st_size, "sha256": digest,
        "command": printable,
    })
    print(f"[fetch] 完成: {dest} ({dest.stat().st_size} bytes, sha256={digest[:16]}…)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
