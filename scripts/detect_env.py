#!/usr/bin/env python3
"""Read-only environment probe for av-studio.

Never writes anything except data/env.json. Never prompts for a password.
Remote SSH checks use BatchMode and short timeouts, so they cannot hang.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (DATA_DIR, SKILL_ROOT, log, now_iso, read_json,
                        run, which, write_json_atomic)

DEFAULT_REMOTE = "192.168.1.19"
DEFAULT_PORT = 22


def _sm_from_name(name: str) -> str | None:
    n = (name or "").upper()
    if "A100" in n or "H100" in n or "H200" in n:
        return "80"
    if "T4" in n or "TURING" in n:
        return "75"
    if "RTX PRO 6000" in n or "BLACKWELL" in n or "5090" in n or "5080" in n or "5070" in n:
        return "120"
    if re.search(r"RTX\s*50\d\d", n):
        return "120"
    if re.search(r"RTX\s*40\d\d", n) or "ADA" in n:
        return "89"
    if re.search(r"RTX\s*30\d\d", n) or "AMPERE" in n:
        return "86"
    if re.search(r"RTX\s*20\d\d", n):
        return "75"
    return None


def _cuda_version() -> tuple[str | None, str]:
    """Return (cuda_version, source)."""
    nvcc = which("nvcc")
    if nvcc:
        r = run([nvcc, "--version"], timeout=8)
        m = re.search(r"release\s+([\d.]+)", r.get("out", "") + r.get("err", ""))
        if m:
            return m.group(1), "nvcc"
    if which("nvidia-smi"):
        r = run(["nvidia-smi"], timeout=8)
        m = re.search(r"CUDA Version:\s*([\d.]+)", r.get("out", ""))
        if m:
            return m.group(1), "nvidia-smi"
    return None, "none"


def _gpu() -> dict | None:
    if not which("nvidia-smi"):
        return None
    r = run([
        "nvidia-smi",
        "--query-gpu=name,memory.total,driver_version",
        "--format=csv,noheader,nounits",
    ], timeout=8)
    if not r["ok"] or not r["out"]:
        return None
    first = r["out"].splitlines()[0]
    parts = [p.strip() for p in first.split(",")]
    if len(parts) < 2:
        return None
    name = parts[0]
    try:
        vram = round(float(parts[1]) / 1024, 1)
    except ValueError:
        vram = None
    return {
        "name": name,
        "vram_gb": vram,
        "sm": _sm_from_name(name),
        "driver": parts[2] if len(parts) > 2 else None,
    }


def _ram_gb() -> float | None:
    system = platform.system()
    if system == "Darwin":
        r = run(["sysctl", "-n", "hw.memsize"], timeout=5)
        if r["ok"]:
            try:
                return round(int(r["out"]) / (1024 ** 3), 1)
            except ValueError:
                pass
    elif system == "Linux":
        try:
            text = Path("/proc/meminfo").read_text(encoding="utf-8")
            m = re.search(r"MemTotal:\s+(\d+)\s+kB", text)
            if m:
                return round(int(m.group(1)) / (1024 ** 2), 1)
        except OSError:
            pass
    elif system == "Windows":
        r = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"], timeout=12)
        if r["ok"]:
            try:
                return round(int(r["out"].strip()) / (1024 ** 3), 1)
            except ValueError:
                pass
    return None


def _tcp_open(host: str, port: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _probe_remote(host: str, port: int, user: str | None) -> dict:
    info = {"host": host, "port": port, "reachable": _tcp_open(host, port),
            "auth": "none", "user": user, "claude_skills": None, "note": ""}
    if not info["reachable"]:
        info["note"] = "port unreachable"
        return info
    if not user:
        info["note"] = "reachable; no SSH user supplied — credentials required for deploy"
        return info
    cmd = [
        "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
        "-o", "StrictHostKeyChecking=accept-new",
        f"{user}@{host}",
        "printf '%s' __AV_OK__; test -d ~/.claude/skills && printf '%s' __SKILLS_YES__ || true",
    ]
    r = run(cmd, timeout=12)
    if r["ok"] and "__AV_OK__" in r["out"]:
        info["auth"] = "key"
        info["claude_skills"] = "__SKILLS_YES__" in r["out"]
    else:
        info["note"] = "SSH auth failed (no usable key); password/credentials required"
    return info


def probe(*, remote_host: str | None, remote_port: int, remote_user: str | None) -> dict:
    cuda, cuda_src = _cuda_version()
    gpu = _gpu()
    caps = {
        "ffmpeg": which("ffmpeg") is not None,
        "ffprobe": which("ffprobe") is not None,
        "ssh": which("ssh") is not None,
        "scp": which("scp") is not None,
        "curl": which("curl") is not None,
        "nvidia_smi": which("nvidia-smi") is not None,
        "tela": which("tela") is not None,
        "comfyui": which("comfyui") is not None or which("ComfyUI") is not None,
    }
    tela_health = None
    if caps["tela"]:
        d = run(["tela", "doctor", "--json"], timeout=20)
        try:
            tela_health = json.loads(d["out"])
        except (json.JSONDecodeError, TypeError):
            tela_health = {"ok": d["ok"], "err": d["err"][:400]}

    if remote_host:
        remote = _probe_remote(remote_host, remote_port, remote_user)
    else:
        remote = {"host": None, "port": remote_port, "reachable": False,
                  "auth": "none", "user": None, "claude_skills": None,
                  "note": "remote probe disabled"}

    return {
        "schema_version": "1.0",
        "host": "local",
        "os": platform.system(),
        "arch": platform.machine(),
        "python": sys.version.split()[0],
        "gpu": gpu,
        "cuda": cuda,
        "cuda_source": cuda_src,
        "ram_gb": _ram_gb(),
        "disk_free_gb": round(shutil.disk_usage(str(SKILL_ROOT)).free / (1024 ** 3), 1),
        "caps": caps,
        "models": {
            "tela_root": os.getenv("TELA_MODELS") or str(Path.home() / ".tela" / "models"),
            "comfy_root": os.getenv("COMFYUI_MODELS") or str(Path.home() / "ComfyUI" / "models"),
        },
        "tela_health": tela_health,
        "remote": remote,
        "checked_at": now_iso(),
        "ttl_hours": 24,
    }


def _fresh(path: Path, ttl_hours: int = 24) -> bool:
    doc = read_json(path)
    if not doc or not doc.get("checked_at"):
        return False
    try:
        t = datetime.fromisoformat(doc["checked_at"].replace("Z", "+00:00"))
    except ValueError:
        return False
    return (datetime.now(timezone.utc) - t).total_seconds() < ttl_hours * 3600


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio read-only environment probe")
    ap.add_argument("--cached", action="store_true", help="reuse fresh env.json if available")
    ap.add_argument("--refresh", action="store_true", help="force re-probe")
    ap.add_argument("--no-remote", action="store_true", help="skip remote SSH probe")
    ap.add_argument("--remote-host", default=DEFAULT_REMOTE)
    ap.add_argument("--remote-port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--remote-user", default=os.getenv("USER"))
    ap.add_argument("--out", default=str(DATA_DIR / "env.json"))
    ap.add_argument("--json", action="store_true", help="print raw JSON to stdout")
    args = ap.parse_args()

    out = Path(args.out)
    if args.cached and not args.refresh and _fresh(out):
        doc = read_json(out, {})
        log(f"[env] using cached {out} ({doc.get('checked_at')})")
    else:
        doc = probe(
            remote_host=None if args.no_remote else args.remote_host,
            remote_port=args.remote_port,
            remote_user=args.remote_user,
        )
        write_json_atomic(out, doc)
        log(f"[env] wrote {out}")

    if args.json:
        print(json.dumps(doc, ensure_ascii=False, indent=2))
        return 0

    gpu = doc.get("gpu") or {}
    caps = doc.get("caps", {})
    remote = doc.get("remote", {})
    print("=== av-studio 环境探测 ===")
    print(f"OS/Arch     : {doc.get('os')} / {doc.get('arch')} (python {doc.get('python')})")
    print(f"GPU         : {gpu.get('name') or '无 CUDA GPU'}"
          + (f"  VRAM={gpu.get('vram_gb')}GB sm_{gpu.get('sm')}" if gpu else ""))
    print(f"CUDA        : {doc.get('cuda') or '未检测到'} ({doc.get('cuda_source')})")
    print(f"RAM / Disk  : {doc.get('ram_gb')}GB / {doc.get('disk_free_gb')}GB free")
    print("组件        : " + " ".join(f"{k}={'✓' if v else '✗'}" for k, v in caps.items()))
    print(f"模型根      : TELA={doc['models']['tela_root']}")
    print(f"              COMFY={doc['models']['comfy_root']}")
    print(f"远端        : {remote.get('host')}:{remote.get('port')} "
          f"reachable={remote.get('reachable')} auth={remote.get('auth')}")
    if remote.get("note"):
        print(f"              {remote['note']}")
    print(f"检查时间    : {doc.get('checked_at')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
