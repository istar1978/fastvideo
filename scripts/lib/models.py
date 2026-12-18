"""Shared VRAM/license -> model decision engine.

Single source of truth used by detect_env (capability hints), select_models
(plan) and deploy (apply). Facts trace to references/model-catalog.md.
"""
from __future__ import annotations

from .common import log

# commercial: "ok" | "conditional" | "no"
# size_is_estimate: True where the exact file size was not published in sources.
MODEL_DB: dict[str, dict] = {
    # ---------------- Tela ----------------
    "minimax_h3_int4": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "ref2v", "v2v", "long-video", "storyboard", "t2i"],
        "min_vram_gb": 3, "quant": "int4/w4a8", "approx_gb": 11.8, "size_is_estimate": False,
        "license": "BUSL-1.1 + MiniMax H3 Community", "commercial": "conditional",
        "license_notes": "Tela: free <$1M revenue; MiniMax H3 excludes US/EU/UK/KR, attribution, >$20M needs licence.",
        "source": "https://huggingface.co/sfumato-ai/MiniMax-H3-INT4",
        "target": "diffusion_models", "filename": "minimax_h3_int4.safetensors",
    },
    "minimax_h3_nvfp4": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "ref2v", "v2v", "long-video", "storyboard"],
        "min_vram_gb": 6, "quant": "nvfp4", "approx_gb": 12.8, "size_is_estimate": False,
        "license": "BUSL-1.1 + MiniMax H3 Community", "commercial": "conditional",
        "license_notes": "Blackwell (sm_120/121) only; same territory/revenue terms as H3.",
        "source": "https://huggingface.co/sfumato-ai/MiniMax-H3-NVFP4",
        "target": "diffusion_models", "filename": "minimax_h3_nvfp4.safetensors",
    },
    "ideogram_46_int8": {
        "engine": "tela", "family": "image", "tasks": ["t2i", "i2i", "image-edit"],
        "min_vram_gb": 3, "quant": "int8", "approx_gb": 8.0, "size_is_estimate": True,
        "license": "Ideogram model card", "commercial": "conditional",
        "license_notes": "Verify Ideogram 4.6 dev license on the model card before commercial output.",
        "source": "https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy",
        "target": "diffusion_models", "filename": "ideogram_4.6_int8_convrot.safetensors",
    },
    "relayvsr": {
        "engine": "tela", "family": "upscale", "tasks": ["upscale", "fix-flicker"],
        "min_vram_gb": 3, "quant": "int8", "approx_gb": 3.0, "size_is_estimate": True,
        "license": "open", "commercial": "ok", "license_notes": "Specific for H3-generated clip flicker; x2/x4.",
        "source": "https://github.com/sfumato-ai/tela", "target": "upscale", "filename": "relayvsr",
    },
    "seedvr2_tela": {
        "engine": "tela", "family": "upscale", "tasks": ["upscale"],
        "min_vram_gb": 3, "quant": "int8", "approx_gb": 3.5, "size_is_estimate": True,
        "license": "open", "commercial": "ok", "license_notes": "seedvr2 / seedvr2-7b via --upscaler.",
        "source": "https://github.com/sfumato-ai/tela", "target": "upscale", "filename": "seedvr2",
    },
    # ---------------- ComfyUI ----------------
    "wan22": {
        "engine": "comfyui", "family": "video", "tasks": ["t2v", "i2v", "flf2v", "animate", "s2v"],
        "min_vram_gb": 8, "quant": "gguf-q4/int8/bf16", "approx_gb": 10.0, "size_is_estimate": True,
        "license": "Apache-2.0", "commercial": "ok", "license_notes": "No territory or revenue limits; largest workflow ecosystem.",
        "source": "https://huggingface.co/Wan-AI", "target": "diffusion_models", "filename": "wan2.2_i2v_a14b.safetensors",
        "nodes": ["ComfyUI-WanVideoWrapper", "ComfyUI-KJNodes", "comfyui_controlnet_aux"],
    },
    "wan22_5b_ti2v": {
        "engine": "comfyui", "family": "video", "tasks": ["t2v", "i2v"],
        "min_vram_gb": 8, "quant": "bf16/int8", "approx_gb": 10.0, "size_is_estimate": True,
        "license": "Apache-2.0", "commercial": "ok", "license_notes": "5B TI2V, the low-VRAM Wan 2.2 variant.",
        "source": "https://huggingface.co/Wan-AI", "target": "diffusion_models", "filename": "wan2.2_ti2v_5b.safetensors",
        "nodes": ["ComfyUI-WanVideoWrapper", "ComfyUI-KJNodes"],
    },
    "ltx25": {
        "engine": "comfyui", "family": "video", "tasks": ["t2v", "i2v", "flf2v", "dfr", "multishot", "upscale"],
        "min_vram_gb": 16, "quant": "int8/fp8", "approx_gb": 22.0, "size_is_estimate": True,
        "license": "LTX-2.x Community", "commercial": "conditional",
        "license_notes": "Free for annual revenue <$10M; native audio+4K+multishot.",
        "source": "https://huggingface.co/Lightricks", "target": "diffusion_models", "filename": "ltx-2.5-22b-dev.safetensors",
        "nodes": ["ComfyUI-LTXVideo"],
    },
    "hunyuanvideo15": {
        "engine": "comfyui", "family": "video", "tasks": ["t2v", "i2v", "upscale"],
        "min_vram_gb": 14, "quant": "bf16/int8", "approx_gb": 17.0, "size_is_estimate": True,
        "license": "Tencent Hunyuan Community", "commercial": "conditional",
        "license_notes": "Commercial but excludes EU/UK/South Korea; 8.3B, 480p/720p + SR distill.",
        "source": "https://huggingface.co/tencent", "target": "diffusion_models", "filename": "hunyuanvideo1.5_720p.safetensors",
        "nodes": ["ComfyUI-HunyuanVideoWrapper"],
    },
    "flux3_klein_int8": {
        "engine": "comfyui", "family": "image", "tasks": ["t2i", "i2i", "image-edit"],
        "min_vram_gb": 8, "quant": "int8/gguf", "approx_gb": 5.6, "size_is_estimate": False,
        "license": "FLUX Kommunity License v1.0", "commercial": "conditional",
        "license_notes": "Free output for annual revenue <$5M; default local Flux model.",
        "source": "https://huggingface.co/black-forest-labs", "target": "diffusion_models", "filename": "flux3_klein_int8.safetensors",
        "nodes": ["ComfyUI-Flux"],
    },
    "flux2_klein_4b": {
        "engine": "comfyui", "family": "image", "tasks": ["t2i", "i2i"],
        "min_vram_gb": 8, "quant": "bf16/fp8", "approx_gb": 4.0, "size_is_estimate": True,
        "license": "Apache-2.0", "commercial": "ok", "license_notes": "4-step distilled, any company size may use commercially.",
        "source": "https://huggingface.co/black-forest-labs", "target": "diffusion_models", "filename": "flux2_klein_4b.safetensors",
        "nodes": ["ComfyUI-Flux"],
    },
    "qwen_image_21_int8": {
        "engine": "comfyui", "family": "image", "tasks": ["t2i", "i2i", "image-edit", "remove-bg"],
        "min_vram_gb": 8, "quant": "int8-convrot/gguf-q4", "approx_gb": 6.76, "size_is_estimate": False,
        "license": "Qwen Research License", "commercial": "no",
        "license_notes": "NON-COMMERCIAL ONLY, must display 'Built with Qwen'. Native RGBA alpha, 2K, <=10 refs.",
        "source": "https://huggingface.co/Comfy-Org/Qwen-Image-2.1", "target": "diffusion_models", "filename": "qwen_image_2.1_int8_convrot.safetensors",
        "nodes": [], "license_file": "qwen3vl_8b_int8",
    },
    "qwen_image_2512": {
        "engine": "comfyui", "family": "image", "tasks": ["t2i", "i2i", "image-edit"],
        "min_vram_gb": 12, "quant": "bf16/int8", "approx_gb": 13.0, "size_is_estimate": True,
        "license": "Apache-2.0", "commercial": "ok", "license_notes": "Commercial-safe alternative to Qwen-Image 2.1; great Chinese typography.",
        "source": "https://huggingface.co/Qwen", "target": "diffusion_models", "filename": "qwen_image_2512.safetensors",
        "nodes": [],
    },
    "seedvr2_3b_int8": {
        "engine": "comfyui", "family": "upscale", "tasks": ["upscale"],
        "min_vram_gb": 8, "quant": "int8-convrot", "approx_gb": 3.5, "size_is_estimate": True,
        "license": "open", "commercial": "ok", "license_notes": "1-step + tiled VAE, arbitrary length; 8GB with blocks_to_swap 16-24.",
        "source": "https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler", "target": "diffusion_models", "filename": "seedvr2_3b_int8_convrot.safetensors",
        "nodes": ["ComfyUI-SeedVR2_VideoUpscaler"],
    },
    "seedvr2_7b": {
        "engine": "comfyui", "family": "upscale", "tasks": ["upscale"],
        "min_vram_gb": 16, "quant": "fp8/bf16/int8", "approx_gb": 14.0, "size_is_estimate": True,
        "license": "open", "commercial": "ok", "license_notes": "7B; template keeps first 96 frames; lab colour match best.",
        "source": "https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler", "target": "diffusion_models", "filename": "seedvr2_ema_7b_fp16.safetensors",
        "nodes": ["ComfyUI-SeedVR2_VideoUpscaler"],
    },
    "recavsr": {
        "engine": "comfyui", "family": "upscale", "tasks": ["upscale"],
        "min_vram_gb": 8, "quant": "int8-convrot", "approx_gb": 6.27, "size_is_estimate": False,
        "license": "open", "commercial": "ok", "license_notes": "1-step x4 based on Wan2.2 TI2V-5B; streaming decode.",
        "source": "https://github.com/", "target": "diffusion_models", "filename": "recavsr_int8.safetensors",
        "nodes": ["ComfyUI-ReCaVSR"],
    },
    "kandinsky_sr": {
        "engine": "comfyui", "family": "upscale", "tasks": ["upscale"],
        "min_vram_gb": 11, "quant": "bf16", "approx_gb": 3.0, "size_is_estimate": True,
        "license": "MIT", "commercial": "ok", "license_notes": "x2/2.25/x4, 361-frame sliding window; licence-safe.",
        "source": "https://github.com/", "target": "diffusion_models", "filename": "kandinsky_video_sr_2.0.safetensors",
        "nodes": ["ComfyUI-KandinskySR"],
    },
    "ace_step_15": {
        "engine": "comfyui", "family": "audio", "tasks": ["music", "sfx"],
        "min_vram_gb": 8, "quant": "int8/bf16", "approx_gb": 4.5, "size_is_estimate": True,
        "license": "MIT", "commercial": "ok", "license_notes": "2B/XL4B, 10s-10min, 50+ languages; MIT allows commercial output.",
        "source": "https://huggingface.co/Comfy-Org/ACE-Step-1.5", "target": "diffusion_models", "filename": "ace_step_1.5_turbo_aio.safetensors",
        "nodes": ["ComfyUI-ACE-Step"],
    },
    "minimax_music3": {
        "engine": "comfyui", "family": "audio", "tasks": ["music"],
        "min_vram_gb": 12, "quant": "int8-text/fp16-dit", "approx_gb": 16.0, "size_is_estimate": True,
        "license": "MiniMax-Music3 Community", "commercial": "conditional",
        "license_notes": "Free <$20M; display 'MiniMax-Music3' and disclose AI output; up to 5min.",
        "source": "https://huggingface.co/Comfy-Org", "target": "diffusion_models", "filename": "minimax_music3_dit_fp16.safetensors",
        "nodes": ["ComfyUI-MiniMaxMusic3"],
    },
    "mmaudio": {
        "engine": "comfyui", "family": "audio", "tasks": ["dub-audio", "sfx"],
        "min_vram_gb": 8, "quant": "bf16", "approx_gb": 2.0, "size_is_estimate": True,
        "license": "open", "commercial": "ok", "license_notes": "Video-to-audio / Foley sync; ComfyUI-MMAudio.",
        "source": "https://github.com/", "target": "diffusion_models", "filename": "mmaudio.safetensors",
        "nodes": ["ComfyUI-MMAudio"],
    },
}

for _key, _model in MODEL_DB.items():
    _model.setdefault("id", _key)

TELA_SM = {"75", "86", "89", "120", "121"}
TASK_ALIASES = {
    "text-to-video": "t2v", "image-to-video": "i2v", "text-to-image": "t2i",
    "image-edit": "i2i", "editing": "image-edit", "super-resolution": "upscale",
    "4k": "upscale", "voice": "dub-audio", "music": "music",
}


def normalize_task(task: str) -> str:
    t = (task or "").strip().lower()
    return TASK_ALIASES.get(t, t)


def tela_supported(cuda: str | None, sm: str | None) -> tuple[bool, str]:
    """Return (supported, reason)."""
    if not cuda:
        return False, "CUDA version unknown"
    try:
        major = int(str(cuda).split(".")[0])
    except ValueError:
        return False, f"bad CUDA version {cuda!r}"
    if major < 12 or (major == 12 and str(cuda) < "12.8"):
        return False, f"CUDA {cuda} < 12.8 required by Tela"
    if sm and str(sm) not in TELA_SM:
        return False, f"GPU sm_{sm} not supported by Tela (need {sorted(TELA_SM)})"
    return True, "ok"


def tier_for(vram_gb: float | None) -> str:
    if not vram_gb or vram_gb <= 0:
        return "none"
    if vram_gb < 8:
        return "3-8gb"
    if vram_gb < 16:
        return "8-16gb"
    if vram_gb < 24:
        return "16-24gb"
    if vram_gb < 48:
        return "24-48gb"
    return "48-96gb"


def license_status(model: dict, commercial: bool) -> tuple[bool, list[str]]:
    """Return (usable, warnings). 'no' is excluded for commercial projects."""
    c = model.get("commercial", "ok")
    notes = model.get("license_notes", "")
    warnings: list[str] = []
    if commercial and c == "no":
        return False, [f"LICENSE BLOCK: {notes}"]
    if c == "conditional":
        warnings.append(notes or f"{model['id']} has conditional commercial license")
    elif c == "no":
        warnings.append(notes or "non-commercial license")
    if model.get("size_is_estimate"):
        warnings.append("download size is an estimate; verify on model card")
    return True, warnings


def decide(*, vram_gb: float | None, cuda: str | None, sm: str | None,
           disk_free_gb: float | None, commercial: bool,
           tasks: list[str]) -> dict:
    """Build a deploy-plan-shaped decision. Never mutates the system."""
    from .common import now_iso

    blockers: list[str] = []
    items: list[dict] = []
    tela_ok, tela_reason = tela_supported(cuda, sm)

    if not vram_gb or vram_gb <= 0:
        blockers.append("no CUDA GPU detected — generation blocked; planning/ffmpeg/trends only")

    for raw in tasks:
        task = normalize_task(raw)
        candidates: list[tuple[dict, list[str]]] = []
        for m in MODEL_DB.values():
            if task not in m.get("tasks", []):
                continue
            if m["engine"] == "tela" and not tela_ok:
                continue
            if (m["min_vram_gb"] or 0) > (vram_gb or 0):
                continue
            ok, warnings = license_status(m, commercial)
            if not ok:
                for w in warnings:
                    blockers.append(f"{task}: {w}")
                continue
            candidates.append((m, warnings))

        if not candidates:
            blockers.append(
                f"{task}: no compatible model (VRAM={vram_gb}GB, CUDA={cuda}, sm={sm}, "
                f"tela={'yes' if tela_ok else 'no: ' + tela_reason})"
            )
            continue

        # Commercial: safest licence first. Non-commercial: Tela fastest path first.
        if commercial:
            candidates.sort(key=lambda x: (
                0 if x[0]["commercial"] == "ok" else 1,
                0 if x[0]["engine"] == "tela" else 1,
                x[0]["min_vram_gb"],
            ))
        else:
            candidates.sort(key=lambda x: (
                0 if x[0]["engine"] == "tela" else 1,
                0 if x[0]["commercial"] == "ok" else 1,
                x[0]["min_vram_gb"],
            ))
        m, warnings = candidates[0]
        items.append({
            "task": task,
            "engine": m["engine"],
            "model_id": m["id"],
            "quant": m["quant"],
            "min_vram_gb": m["min_vram_gb"],
            "approx_download_gb": m["approx_gb"],
            "size_is_estimate": m["size_is_estimate"],
            "source_url": m["source"],
            "target_path": f"$MODELS/{m['target']}/{m['filename']}",
            "license": m["license"],
            "license_ok": True,
            "warnings": warnings,
            "nodes": m.get("nodes", []),
        })

    total = round(sum(i["approx_download_gb"] for i in items), 1)
    feasible = (disk_free_gb is not None and disk_free_gb >= total * 1.5) if disk_free_gb is not None else None
    if disk_free_gb is not None and not feasible:
        blockers.append(f"disk: {disk_free_gb}GB free < 1.5x plan ({round(total * 1.5, 1)}GB)")

    return {
        "schema_version": "1.0",
        "created_at": now_iso(),
        "target": "local",
        "commercial": commercial,
        "env_summary": {"vram_gb": vram_gb, "cuda": cuda, "sm": sm, "disk_free_gb": disk_free_gb},
        "tela": {"supported": tela_ok, "reason": tela_reason},
        "tier": tier_for(vram_gb),
        "items": items,
        "total_download_gb": total,
        "disk_feasible": feasible,
        "commands": [],
        "blockers": blockers,
        "verdict": "blocked" if blockers else "recommend",
    }
