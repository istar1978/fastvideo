#!/usr/bin/env python3
"""Submit a ComfyUI API-format workflow, poll history, fetch outputs.

Uses only urllib (stdlib). DRY-RUN BY DEFAULT: pass --submit to actually POST.
Expected workflow format: {"node_id": {"class_type": "...", "inputs": {...}}}
(ComfyUI "API format", not the UI graph with a "nodes" array).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (DATA_DIR, append_jsonl, log, now_iso, read_json,
                        sha256_text)


def api(base: str, path: str, *, payload: dict | None = None, timeout: int = 30):
    url = base.rstrip("/") + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} from {url}: {e.read().decode('utf-8', 'replace')[:300]}")


def apply_overrides(wf: dict, overrides: list[str]) -> None:
    for ov in overrides:
        if "=" not in ov:
            log(f"[comfy] bad --set '{ov}' (expected node.input=value)")
            continue
        left, raw = ov.split("=", 1)
        if "." not in left:
            log(f"[comfy] bad --set '{ov}' (expected node.input=value)")
            continue
        node, key = left.split(".", 1)
        if node not in wf or key not in wf[node].get("inputs", {}):
            log(f"[comfy] --set target missing: {node}.{key}")
            continue
        try:
            val = json.loads(raw)
        except json.JSONDecodeError:
            val = raw
        wf[node]["inputs"][key] = val


def class_types(wf: dict) -> set[str]:
    return {v.get("class_type") for v in wf.values() if isinstance(v, dict) and v.get("class_type")}


def check_nodes(base: str, wf: dict) -> list[str]:
    info = api(base, "/object_info", timeout=20)
    have = set(info.keys())
    return sorted(t for t in class_types(wf) if t and t not in have)


def wait_history(base: str, prompt_id: str, timeout_s: int = 3600) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        hist = api(base, f"/history/{urllib.parse.quote(prompt_id)}", timeout=20)
        entry = hist.get(prompt_id)
        if entry:
            status = (entry.get("status") or {}).get("status_str")
            if status == "success" or status == "error":
                return entry
        time.sleep(2)
    raise TimeoutError(f"history for {prompt_id} not finished within {timeout_s}s")


def fetch_outputs(base: str, history: dict, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    for node_out in (history.get("outputs") or {}).values():
        for key in ("images", "gifs", "videos", "audio"):
            for item in node_out.get(key, []) or []:
                fn = item.get("filename")
                if not fn:
                    continue
                q = urllib.parse.urlencode({
                    "filename": fn,
                    "subfolder": item.get("subfolder", ""),
                    "type": item.get("type", "output"),
                })
                url = base.rstrip("/") + "/view?" + q
                dest = out_dir / fn
                with urllib.request.urlopen(url, timeout=60) as resp, dest.open("wb") as f:
                    f.write(resp.read())
                saved.append(str(dest))
    return saved


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio ComfyUI runner (dry-run by default)")
    ap.add_argument("--base-url", default="http://127.0.0.1:8188")
    ap.add_argument("--workflow", required=True, help="API-format workflow JSON")
    ap.add_argument("--set", action="append", default=[], help="node.input=value (repeatable)")
    ap.add_argument("--check", action="store_true", help="check node availability via /object_info")
    ap.add_argument("--project")
    ap.add_argument("--shot")
    ap.add_argument("--out-dir")
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--submit", action="store_true", help="actually POST and poll")
    args = ap.parse_args()

    wf = read_json(args.workflow)
    if not wf or not isinstance(wf, dict):
        log(f"[comfy] invalid workflow: {args.workflow}")
        return 2
    # Templates carry a leading-underscore _meta block for humans; strip it before POST.
    for _k in [k for k in wf if str(k).startswith("_")]:
        wf.pop(_k)
    apply_overrides(wf, args.set)

    print("=== ComfyUI 提交预览 ===")
    print(f"base_url : {args.base_url}")
    print(f"workflow : {args.workflow}")
    print(f"节点类型 : {', '.join(sorted(class_types(wf)))}")
    print(f"overrides: {args.set or '(none)'}")

    if args.check:
        try:
            missing = check_nodes(args.base_url, wf)
        except Exception as e:
            log(f"[comfy] /object_info failed: {e}")
            return 2
        if missing:
            print("缺失节点: " + ", ".join(missing))
            return 1
        print("[comfy] 所有节点可用")
        if not args.submit:
            return 0

    if not args.submit:
        print("\n[dry-run] 未提交。加 --submit（可配 --check）真正执行。")
        return 0

    client_id = str(uuid.uuid4())
    try:
        resp = api(args.base_url, "/prompt",
                   payload={"prompt": wf, "client_id": client_id}, timeout=30)
    except Exception as e:
        log(f"[comfy] POST /prompt failed: {e}")
        return 2
    pid = resp.get("prompt_id")
    if not pid:
        log(f"[comfy] no prompt_id in response: {resp}")
        return 2
    print(f"[comfy] submitted prompt_id={pid}")
    try:
        hist = wait_history(args.base_url, pid, timeout_s=args.timeout)
    except Exception as e:
        log(f"[comfy] wait failed: {e}")
        return 2
    status = (hist.get("status") or {}).get("status_str")
    if status != "success":
        log(f"[comfy] generation status={status}: {json.dumps(hist.get('status'), ensure_ascii=False)[:500]}")
        return 1

    out_dir = Path(args.out_dir or (Path(args.project) / "renders" if args.project else "renders"))
    saved = fetch_outputs(args.base_url, hist, out_dir)
    print("[comfy] outputs: " + (", ".join(saved) or "(none)"))
    append_jsonl(DATA_DIR / "provenance.jsonl", {
        "ts": now_iso(), "shot_id": args.shot, "engine": "comfyui",
        "model": Path(args.workflow).stem, "prompt_sha256": sha256_text(json.dumps(wf, sort_keys=True)),
        "prompt_id": pid, "outputs": saved, "client_id": client_id,
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
