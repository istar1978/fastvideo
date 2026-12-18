#!/usr/bin/env python3
"""Offline self-test: decision tables + schemas + IP negative cases.

No GPU, no network, no third-party packages. Run: python3 scripts/selftest.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import ip_consistency_errors, validate_schema
from lib.models import decide, license_status, tela_supported, tier_for, MODEL_DB
from project import valid_resolution

PASS = 0
FAIL = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ok  {name}")
    else:
        FAIL += 1
        print(f"  FAIL {name}  {detail}")


def main() -> int:
    print("=== av-studio selftest ===")
    print("[1] Tela 硬门控")
    check("CUDA 12.6 被拒", not tela_supported("12.6", "89")[0])
    check("CUDA 12.8 通过", tela_supported("12.8", "89")[0])
    check("sm_80(A100) 被拒", not tela_supported("12.8", "80")[0])
    check("sm_120 通过", tela_supported("12.8", "120")[0])
    check("无 CUDA 被拒", not tela_supported(None, "89")[0])

    print("[2] 显存分层")
    check("8GB -> 8-16gb", tier_for(8) == "8-16gb")
    check("4GB -> 3-8gb", tier_for(4) == "3-8gb")
    check("无 GPU -> none", tier_for(None) == "none")
    check("20GB -> 16-24gb", tier_for(20) == "16-24gb")
    check("24GB -> 24-48gb", tier_for(24) == "24-48gb")

    print("[2b] 分辨率几何")
    check("640x360 被拒(非32倍数)", not valid_resolution("640x360"))
    check("640x384 通过", valid_resolution("640x384"))

    print("[3] 许可门控")
    ok, warns = license_status(MODEL_DB["qwen_image_21_int8"], commercial=True)
    check("商用屏蔽 Qwen-Image 2.1", not ok, str(warns))
    ok, warns = license_status(MODEL_DB["wan22"], commercial=True)
    check("Wan 2.2 商用可用", ok and not any("LICENSE" in w for w in warns), str(warns))
    ok, warns = license_status(MODEL_DB["ltx25"], commercial=True)
    check("LTX-2.5 商用条件警告", ok and any("$10M" in w for w in warns), str(warns))

    print("[4] 决策表")
    low = decide(vram_gb=8, cuda="12.8", sm="86", disk_free_gb=500,
                 commercial=False, tasks=["upscale"])
    ids = {i["model_id"] for i in low["items"]}
    check("8GB 不推荐 SeedVR2 7B", "seedvr2_7b" not in ids, str(ids))
    check("8GB 有可用超分模型", bool(ids & {"recavsr", "relayvsr", "seedvr2_tela"}), str(ids))
    high = decide(vram_gb=24, cuda="12.8", sm="89", disk_free_gb=1000,
                  commercial=False, tasks=["t2v"])
    check("24GB t2v 走 Tela H3", high["items"][0]["engine"] == "tela", str(high["items"]))
    nogpu = decide(vram_gb=None, cuda=None, sm=None, disk_free_gb=1000,
                   commercial=False, tasks=["t2v"])
    check("无 GPU 判 blocked", nogpu["verdict"] == "blocked", str(nogpu["blockers"]))
    comm = decide(vram_gb=24, cuda="12.8", sm="89", disk_free_gb=1000,
                  commercial=True, tasks=["t2v"])
    check("商用优先 Apache(Wan 2.2)", comm["items"][0]["model_id"] == "wan22",
          str(comm["items"][0]))
    small_disk = decide(vram_gb=24, cuda="12.8", sm="89", disk_free_gb=2,
                        commercial=False, tasks=["t2v"])
    check("磁盘不足判 blocked", small_disk["verdict"] == "blocked",
          str(small_disk["blockers"]))

    print("[5] Schema 校验")
    good_manifest = {
        "schema_version": "1.0", "id": "p1", "logline": "x", "duration_sec": 5,
        "aspect": "16:9", "resolution": "1920x1080", "fps": 24, "language": "zh",
        "commercial": False, "style_id": "s1",
        "ip_assets": [{"id": "cat", "anchor_phrase": "a cat"}],
        "shots": [{"id": "sh1", "duration_sec": 5, "ip_refs": ["cat"],
                   "style_id": "s1", "prompt": "a cat sits"}],
    }
    check("合法 manifest 通过", validate_schema(good_manifest, "manifest") == [],
          str(validate_schema(good_manifest, "manifest")))
    broken = dict(good_manifest)
    broken["shots"] = [{"id": "sh1", "duration_sec": 5, "ip_refs": ["missing"],
                        "style_id": "wrong", "prompt": "x"}]
    errs = validate_schema(broken, "manifest")
    check("坏 ip_ref 被拦截", any("ip_ref" in e for e in errs), str(errs))
    check("style_id 不一致被拦截", any("style_id" in e for e in errs), str(errs))
    good_lock = {"schema_version": "1.0", "assets": {
        "cat": {"kind": "character", "anchor_phrase": "a cat", "seed": 42}}}
    check("合法 ip-lock 通过", validate_schema(good_lock, "ip-lock") == [])
    bad_lock = {"schema_version": "1.0", "assets": {
        "cat": {"kind": "cat", "anchor_phrase": "", "seed": "x"}}}
    check("坏 ip-lock 被拦截", len(validate_schema(bad_lock, "ip-lock")) >= 3)

    print("[6] IP 一致性负例")
    lock_ok = {"assets": {"cat": {"anchor_phrase": "a cat", "seed": 42}}}
    check("一致镜头无误", ip_consistency_errors(good_manifest, lock_ok) == [])
    check("缺失 ref 被拦", len(ip_consistency_errors(broken, lock_ok)) > 0)
    strict_bad = {"shots": [{"id": "sh1", "ip_refs": ["cat"], "prompt": "a dog"}]}
    check("strict anchor 缺失被拦",
          len(ip_consistency_errors(strict_bad, lock_ok, strict_anchor=True)) > 0)

    print(f"\n结果: {PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
