#!/usr/bin/env python3
"""Offline self-test: decision tables + schemas + IP negative cases.

No GPU, no network, no third-party packages. Run: python3 scripts/selftest.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import ip_consistency_errors, validate_schema
from lib.models import (MODEL_DB, LORA_DB, decide, expand_lora_set, license_status,
                        lora_flag, lora_for_effect, tela_supported, tier_for)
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

    print("[4b] Tela 扩展模型与微调效果")
    new_ids = {"minimax_h3_ref2va_int8", "minimax_h3_image_int8", "minimax_h3_fl2va",
               "fasth3_omni", "pi_h3", "viggle_remake_int4", "ideogram_46_bf16",
               "h3_controlnet_union_v2", "taomate_refvsr", "qwen3vl_32b_h3_int4"}
    check("新增 Tela 家族齐全", new_ids <= set(MODEL_DB), str(new_ids - set(MODEL_DB)))
    check("中文效果词解析(写实)", lora_for_effect("写实")[0]["id"] == "mmh3_realism_slider")
    check("英文效果词解析(turbo)", lora_for_effect("turbo")[0]["id"] == "h3_fl2v_turbo_4step")
    check("未知效果词返回空", lora_for_effect("不存在的效果") == [])
    check("INT8 LoRA -> fold", lora_flag("mmh3_realism_slider", quant="dit=int8").endswith(":fold"))
    check("INT4 LoRA -> branch(覆盖 fold)", lora_flag("mmh3_realism_slider", quant="dit=int4").endswith(":branch"))
    check("auto + NVFP4 -> branch", lora_flag("h3_combat_v2", quant="dit=nvfp4").endswith(":branch"))
    check("强度覆盖生效", ":0.55:" in lora_flag("h3_combat_v2", quant="dit=int8", strength=0.55))
    check("本地 LoRA 无仓库", LORA_DB["h3_combat_v2"]["source"] == "local")

    print("[4d] ModelScope 视频微调效果")
    ms_ids = {"wan22_moviigen", "wan22_accvid_10step", "wan22_camera_pushin",
              "ltx25_cinemagraph", "h3_world_control", "wan22_chibi_boy_high",
              "wan22_sanguo_high", "ltx23_natural_camera"}
    check("新增视频微调齐全", ms_ids <= set(LORA_DB), str(ms_ids - set(LORA_DB)))
    check("电影感解析到 MoviiGen", lora_for_effect("电影感")[0]["id"] == "wan22_moviigen")
    check("推镜解析到 camera push-in", lora_for_effect("推镜")[0]["id"] == "wan22_camera_pushin")
    check("cinemagraph 解析", lora_for_effect("cinemagraph")[0]["id"] == "ltx25_cinemagraph")
    check("h3-world 解析", lora_for_effect("h3-world")[0]["id"] == "h3_world_control")
    check("Wan 高低噪成对展开", expand_lora_set(["wan22_chibi_boy_high"]) ==
          ["wan22_chibi_boy_high", "wan22_chibi_boy_low"])
    check("ModelScope 源被识别", "modelscope.cn" in LORA_DB["wan22_moviigen"]["source"])
    check("触发词已登记", "Push-in camera" == LORA_DB["wan22_camera_pushin"]["trigger"])

    print("[4c] 镜像下载器")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fetch_model
    sp = fetch_model.spec_for("minimax_h3_int4")
    check("模型 spec 解析", sp is not None and sp["kind"] == "model" and sp["target"] == "diffusion_models", str(sp))
    sp_l = fetch_model.spec_for("h3_combat_v2")
    check("本地 LoRA spec 标记为无仓库", sp_l is not None and sp_l["repo"] is None, str(sp_l))
    cmd = fetch_model.build_command(sp, "hf-mirror", Path("/models"), "sfumato-ai/MiniMax-H3-INT4", None)
    check("hf-mirror 命令带 HF_ENDPOINT", cmd["env"].get("HF_ENDPOINT") == "https://hf-mirror.com", str(cmd["env"]))
    check("下载落盘路径正确",
          cmd["dest"].parts[-2:] == ("diffusion_models", "minimax_h3_int4.safetensors"),
          str(cmd["dest"]))
    sp_pk = fetch_model.spec_for("qwen3vl_2b_plato_key")
    cmd_pk = fetch_model.build_command(sp_pk, "hf-mirror", Path("/models"),
                                       "sfumato-ai/tela-showcase", None)
    check("repo_path 覆盖生效", cmd_pk["dest"].parts[-2:] ==
          ("plato_keys", "qwen3vl_2b_to_h3_32b_ridge.safetensors"), str(cmd_pk["dest"]))
    check("repo_path 用于远端 include", "--include" in cmd_pk["argv"] and
          cmd_pk["argv"][cmd_pk["argv"].index("--include") + 1] ==
          "plato-keys/keys/qwen3vl_2b_to_h3_32b_ridge.safetensors", str(cmd_pk["argv"]))
    check("dataset 仓库带 --repo-type", "--repo-type" in cmd_pk["argv"] and
          cmd_pk["argv"][cmd_pk["argv"].index("--repo-type") + 1] == "dataset", str(cmd_pk["argv"]))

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

    print("[7] Prompt lint 与 QA 判定")
    from prompt_lint import lint
    from qa_video import verdict

    style = {"id": "s1", "prompt_suffix": "hand-painted animation, warm", "style_lock_negative": "photorealistic"}
    lock = {"assets": {"cat": {"anchor_phrase": "an orange tabby", "seed": 42}}}
    ok_shot = {"id": "a", "duration_sec": 5, "ip_refs": ["cat"],
               "prompt": "an orange tabby, hand-painted animation, warm, holds a fish"}
    ok_man = {"id": "p", "shots": [ok_shot]}
    e, w = lint(ok_man, style, lock, None, 8.0, 3.0)
    check("合规 shot 无 error", e == [], str(e))
    bad_style = {"id": "p", "shots": [{"id": "a", "duration_sec": 5, "ip_refs": ["cat"], "prompt": "an orange tabby"}]}
    e, _ = lint(bad_style, style, lock, None, 8.0, 3.0)
    check("缺风格块被拦", any("style block" in x for x in e), str(e))
    e, w = lint({"shots": [{"id": "a", "duration_sec": 15, "ip_refs": ["cat"],
                            "prompt": "an orange tabby, hand-painted animation, warm then salt then fry"}]},
                style, lock, None, 8.0, 3.0)
    check("过长镜头告警", any("duration" in x for x in w), str(w))
    check("多动作连接词告警", any("multi-beat" in x for x in w), str(w))
    e, w = lint({"shots": [{"id": f"c{i}", "duration_sec": 5, "ip_refs": ["cat"], "chain": True,
                            "prompt": "an orange tabby, hand-painted animation, warm"} for i in range(4)]},
                style, lock, None, 8.0, 3.0)
    check("chain>3 被拦", any("chain run" in x for x in e), str(e))
    st, iss = verdict({"flicker_std": 3.0, "freezes": [], "black_frame_count": 0, "jump_spikes": []}, False)
    check("闪烁超阈值判 warn", st == "warn", str(iss))
    st, _ = verdict({"flicker_std": 1.0, "freezes": [], "black_frame_count": 0, "jump_spikes": []}, False)
    check("正常片段判 ok", st == "ok")

    print(f"\n结果: {PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
