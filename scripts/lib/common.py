"""Zero-dependency shared utilities for av-studio.

Every function here is standard-library only so the skill runs in a bare
Claude Code environment. All JSON writes are atomic.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = SKILL_ROOT / "data"
ASSETS_DIR = SKILL_ROOT / "assets"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


def ensure_dir(path: Path | str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def read_json(path: Path | str, default=None):
    p = Path(path)
    if not p.exists():
        return default
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json_atomic(path: Path | str, obj) -> None:
    p = Path(path)
    ensure_dir(p.parent)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def read_jsonl(path: Path | str) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def append_jsonl(path: Path | str, obj: dict) -> None:
    p = Path(path)
    ensure_dir(p.parent)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def sha256_file(path: Path | str) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def which(bin_name: str) -> str | None:
    return shutil.which(bin_name)


def run(cmd: list[str], *, timeout: int = 20, check: bool = False) -> dict:
    """Run a command without a shell. Returns {rc, out, err, ok}."""
    try:
        cp = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, check=False
        )
        res = {"rc": cp.returncode, "out": cp.stdout.strip(), "err": cp.stderr.strip(),
               "ok": cp.returncode == 0}
    except FileNotFoundError as e:
        res = {"rc": 127, "out": "", "err": str(e), "ok": False}
    except subprocess.TimeoutExpired as e:
        res = {"rc": 124, "out": (e.stdout or ""), "err": "timeout", "ok": False}
    if check and not res["ok"]:
        raise RuntimeError(f"command failed: {cmd!r}: {res['err']}")
    return res


# ---------------------------------------------------------------- validation

def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate_doc(doc: dict, kind: str) -> list[str]:
    """Return a list of validation errors. Empty list == valid."""
    errs: list[str] = []
    if not isinstance(doc, dict):
        return [f"{kind}: expected object"]

    def req(key):
        if key not in doc:
            errs.append(f"{kind}: missing required field '{key}'")

    if kind == "env":
        for k in ("schema_version", "host", "os", "arch", "caps", "checked_at"):
            req(k)
        gpu = doc.get("gpu")
        if gpu is not None:
            if not isinstance(gpu, dict):
                errs.append("env.gpu: expected object or null")
            elif not gpu.get("name"):
                errs.append("env.gpu: missing name")
    elif kind == "manifest":
        for k in ("schema_version", "id", "logline", "duration_sec", "aspect",
                  "resolution", "fps", "language", "commercial", "style_id", "shots"):
            req(k)
        if not isinstance(doc.get("shots"), list):
            errs.append("manifest.shots: expected list")
        else:
            assets = {a.get("id") for a in doc.get("ip_assets", []) if isinstance(a, dict)}
            for i, s in enumerate(doc["shots"]):
                if not isinstance(s, dict):
                    errs.append(f"manifest.shots[{i}]: expected object")
                    continue
                for k in ("id", "duration_sec", "ip_refs", "style_id", "prompt"):
                    if k not in s:
                        errs.append(f"manifest.shots[{i}]: missing '{k}'")
                for ref in s.get("ip_refs", []):
                    if ref not in assets:
                        errs.append(f"manifest.shots[{i}]: ip_ref '{ref}' not in ip_assets")
                if s.get("style_id") != doc.get("style_id"):
                    errs.append(f"manifest.shots[{i}]: style_id mismatch")
    elif kind == "ip-lock":
        req("schema_version")
        assets = doc.get("assets")
        if not isinstance(assets, dict):
            errs.append("ip-lock.assets: expected object")
        else:
            for aid, a in assets.items():
                if not isinstance(a, dict):
                    errs.append(f"ip-lock.assets.{aid}: expected object")
                    continue
                for k in ("kind", "anchor_phrase", "seed"):
                    if k not in a:
                        errs.append(f"ip-lock.assets.{aid}: missing '{k}'")
                if a.get("kind") not in ("character", "prop", "scene"):
                    errs.append(f"ip-lock.assets.{aid}: bad kind")
                if not isinstance(a.get("seed"), int):
                    errs.append(f"ip-lock.assets.{aid}: seed must be int")
                if "anchor_phrase" in a and not str(a.get("anchor_phrase") or "").strip():
                    errs.append(f"ip-lock.assets.{aid}: empty anchor_phrase")
    elif kind == "style":
        for k in ("schema_version", "id", "name", "prompt_suffix"):
            req(k)
    elif kind == "deploy-plan":
        for k in ("schema_version", "created_at", "target", "items", "verdict"):
            req(k)
        if not isinstance(doc.get("items"), list):
            errs.append("deploy-plan.items: expected list")
    elif kind == "edit":
        for k in ("schema_version", "fps", "resolution", "video_tracks", "output"):
            req(k)
        if not isinstance(doc.get("video_tracks"), list):
            errs.append("edit.video_tracks: expected list")
    else:
        errs.append(f"unknown schema kind: {kind}")
    return errs


# Public alias used by selftest.py and external callers.
validate_schema = validate_doc


def ip_consistency_errors(manifest: dict, ip_lock: dict, *, strict_anchor: bool = False) -> list[str]:
    """Cross-check manifest shots against the IP lockfile. Returns errors."""
    errs: list[str] = []
    assets = ip_lock.get("assets", {}) if isinstance(ip_lock, dict) else {}
    for s in manifest.get("shots", []):
        sid = s.get("id", "?")
        for ref in s.get("ip_refs", []):
            a = assets.get(ref)
            if not a:
                errs.append(f"{sid}: ip_ref '{ref}' missing in ip-lock")
                continue
            anchor = (a.get("anchor_phrase") or "").strip()
            if not anchor:
                errs.append(f"{sid}: '{ref}' has empty anchor_phrase")
            if strict_anchor and anchor and anchor.lower() not in (s.get("prompt", "") or "").lower():
                errs.append(f"{sid}: prompt missing anchor phrase for '{ref}'")
    return errs


def load_env(path: Path | str | None = None) -> dict:
    return read_json(path or (DATA_DIR / "env.json"), {}) or {}


def load_manifest(path: Path | str) -> dict:
    doc = read_json(path, {})
    if not doc:
        raise FileNotFoundError(path)
    return doc
