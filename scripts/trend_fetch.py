#!/usr/bin/env python3
"""Fetch A/V + image model/tool trends from feeds, rank, gap-analyse vs local env.

Stdlib only. Network failures are recorded, never fatal — a partial digest is
still useful. Community hot lists (Bilibili/Douyin/Reddit) are better served by
the skill's native WebSearch/WebFetch; see references/trends.md.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import DATA_DIR, log, now_iso, read_json, write_json_atomic
from lib.models import MODEL_DB, license_status

FEEDS = [
    {"name": "tela-releases", "type": "atom",
     "url": "https://github.com/sfumato-ai/tela/releases.atom", "tag": "tool"},
    {"name": "comfyui-releases", "type": "atom",
     "url": "https://github.com/comfyanonymous/ComfyUI/releases.atom", "tag": "tool"},
    {"name": "arxiv-cs.CV", "type": "atom",
     "url": "https://export.arxiv.org/rss/cs.CV", "tag": "research"},
    {"name": "hf-trending", "type": "hf", "tag": "model",
     "url": "https://huggingface.co/api/models?sort=trendingScore&direction=-1&limit=30"},
]

KEYWORDS = {
    "video": 3, "image": 2, "audio": 2, "music": 2, "upscal": 3,
    "super-resolution": 3, "comfyui": 3, "wan": 2, "ltx": 2, "flux": 2,
    "seedvr": 3, "h3": 2, "diffusion": 1, "avatar": 2, "lip": 2,
    "tts": 2, "frame interpolation": 2, "video generation": 3, "text to video": 3,
}


def _get(url: str, timeout: int = 10) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "av-studio/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _text(node) -> str:
    return "".join(node.itertext()).strip() if node is not None else ""


def parse_atom(data: bytes, feed: dict) -> list[dict]:
    root = ET.fromstring(data)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entries = root.findall("a:entry", ns) or [e for e in root if e.tag.endswith("entry")]
    out = []
    def pick(el, local: str):
        found = el.find(f"a:{local}", ns)
        if found is None:
            found = next((c for c in el if c.tag.endswith(local)), None)
        return found

    for e in entries[:30]:
        title_el = pick(e, "title")
        link_el = pick(e, "link")
        date_el = pick(e, "updated")
        url = link_el.get("href", "") if link_el is not None else ""
        out.append({
            "title": _text(title_el)[:200],
            "url": url,
            "source": feed["name"],
            "type": feed["tag"],
            "date": _text(date_el)[:30],
            "summary": "",
        })
    return out


def parse_hf(data: bytes, feed: dict) -> list[dict]:
    rows = json.loads(data.decode("utf-8"))
    out = []
    for r in rows[:30]:
        rid = r.get("id", "")
        out.append({
            "title": rid,
            "url": f"https://huggingface.co/{rid}",
            "source": feed["name"],
            "type": "model",
            "date": (r.get("lastModified") or "")[:30],
            "summary": f"downloads={r.get('downloads')} likes={r.get('likes')} "
                       f"pipeline={r.get('pipeline_tag')}",
        })
    return out


def relevance(item: dict) -> int:
    text = (item.get("title", "") + " " + item.get("summary", "")).lower()
    return sum(w for kw, w in KEYWORDS.items() if kw in text)


def gap_analysis(items: list[dict], env: dict) -> list[dict]:
    """Match discovered titles to known models; report VRAM/license fit."""
    vram = (env.get("gpu") or {}).get("vram_gb")
    commercial = False
    gaps = []
    for it in items:
        t = it["title"].lower()
        matched = None
        for mid, m in MODEL_DB.items():
            token = mid.replace("_", " ")
            if mid.replace("_", "") in t.replace("-", "").replace(" ", "") or token in t:
                matched = m
                break
        if not matched:
            continue
        ok, warns = license_status(matched, commercial)
        gaps.append({
            "title": it["title"],
            "model_id": matched["id"],
            "min_vram_gb": matched["min_vram_gb"],
            "your_vram_gb": vram,
            "fits": bool(vram and vram >= matched["min_vram_gb"]),
            "license": matched["license"],
            "license_commercial_ok": ok,
            "warnings": warns[:2],
        })
    return gaps


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio trend fetcher")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--env", default=str(DATA_DIR / "env.json"))
    ap.add_argument("--out", default=str(DATA_DIR / "trends-cache.json"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    out = Path(args.out)
    cached = read_json(out)
    if cached and not args.refresh:
        try:
            age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(
                cached["fetched_at"].replace("Z", "+00:00"))).total_seconds() / 3600
            if age_h < 72:
                log(f"[trends] using cache ({age_h:.1f}h old); --refresh to refetch")
                if args.json:
                    print(json.dumps(cached, ensure_ascii=False, indent=2))
                    return 0
                _print(cached)
                return 0
        except (KeyError, ValueError):
            pass

    items: list[dict] = []
    errors: list[str] = []
    for feed in FEEDS:
        try:
            data = _get(feed["url"])
            parsed = parse_hf(data, feed) if feed["type"] == "hf" else parse_atom(data, feed)
            items += parsed
        except Exception as e:
            errors.append(f"{feed['name']}: {type(e).__name__}: {str(e)[:120]}")

    # dedupe by url, rank by relevance then recency token
    seen = set()
    unique = []
    for it in items:
        if it["url"] in seen:
            continue
        seen.add(it["url"])
        it["relevance"] = relevance(it)
        unique.append(it)
    unique.sort(key=lambda x: (-x["relevance"], x.get("date", "")), reverse=False)
    unique.sort(key=lambda x: x["relevance"], reverse=True)

    env = read_json(args.env, {}) or {}
    cache = {
        "fetched_at": now_iso(),
        "ttl_hours": 72,
        "items": unique[:60],
        "errors": errors,
        "gap_analysis": gap_analysis(unique[:60], env),
        "note": "社区/内容平台热点请用原生 WebSearch/WebFetch 查询；本脚本只抓可结构化的源。",
    }
    write_json_atomic(out, cache)
    if args.json:
        print(json.dumps(cache, ensure_ascii=False, indent=2))
        return 0
    _print(cache)
    return 0


def _print(cache: dict) -> None:
    print("=== av-studio 热点摘要 ===")
    print(f"抓取时间: {cache.get('fetched_at')}  条数: {len(cache.get('items', []))}")
    for e in cache.get("errors", []):
        print(f"  FETCH WARN {e}")
    for it in cache.get("items", [])[:15]:
        print(f"  [{it['relevance']:>2}] {it['type']:<8} {it['title'][:90]}")
    gaps = cache.get("gap_analysis", [])
    if gaps:
        print("--- 本机适配缺口 ---")
        for g in gaps:
            print(f"  {g['title'][:60]}: 需 {g['min_vram_gb']}GB / 你有 {g['your_vram_gb']}GB "
                  f"fits={g['fits']}")
    print(cache.get("note", ""))


if __name__ == "__main__":
    raise SystemExit(main())
