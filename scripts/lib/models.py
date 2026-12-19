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
    # ---- MiniMax-H3 family variants (README: Ref2VA / FL2VA / H3-Image / FastH3 / pi-H3 / Viggle) ----
    "minimax_h3_ref2va_int8": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "ref2v", "v2v", "long-video", "storyboard", "t2i"],
        "min_vram_gb": 3, "quant": "int8-convrot", "approx_gb": 16.0, "size_is_estimate": True,
        "license": "BUSL-1.1 + MiniMax H3 Community", "commercial": "conditional",
        "license_notes": "Main H3 workhorse (pruned INT8-ConvRot); same H3 territory/revenue terms as int4.",
        "source": "https://huggingface.co/Comfy-Org/MiniMax-H3",
        "target": "diffusion_models", "filename": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
    },
    "minimax_h3_image_int8": {
        "engine": "tela", "family": "image", "tasks": ["t2i", "i2i", "image-edit"],
        "min_vram_gb": 3, "quant": "int8-convrot", "approx_gb": 8.0, "size_is_estimate": True,
        "license": "BUSL-1.1 + MiniMax H3 Community", "commercial": "conditional",
        "license_notes": "MiniMax-H3-Image: T2I + editing; chain with --upscaler relayvsr down to 3GB VRAM.",
        "source": "https://huggingface.co/Comfy-Org/MiniMax-H3-Image",
        "target": "diffusion_models", "filename": "minimax_h3_image_pruned_int8_convrot.safetensors",
    },
    "minimax_h3_fl2va": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "flf2v", "ref2v"],
        "min_vram_gb": 6, "quant": "int8-convrot", "approx_gb": 16.0, "size_is_estimate": True,
        "license": "BUSL-1.1 + MiniMax H3 Community", "commercial": "conditional",
        "license_notes": "First-last-frame-to-video + audio (FL2VA); 4-step turbo LoRA available.",
        "source": "https://huggingface.co/Comfy-Org/MiniMax-H3",
        "target": "diffusion_models", "filename": "minimax_h3_hybrid_fl2va_ref2va_b25.safetensors",
    },
    "fasth3_omni": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "ref2v", "long-video"],
        "min_vram_gb": 6, "quant": "int8-convrot", "approx_gb": 12.0, "size_is_estimate": True,
        "license": "BUSL-1.1 + model card", "commercial": "conditional",
        "license_notes": "FastVideo FastH3-Omni: distilled omni (T2V/I2V/ref) — verify model card before commercial use.",
        "source": "https://huggingface.co/FastVideo/FastH3-Omni-Comfy",
        "target": "diffusion_models", "filename": "fasth3_omni_int8_convrot.safetensors",
    },
    "pi_h3": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "ref2v"],
        "min_vram_gb": 6, "quant": "bf16/int8", "approx_gb": 10.0, "size_is_estimate": True,
        "license": "BUSL-1.1 + model card", "commercial": "conditional",
        "license_notes": "pi-H3 / PiFlow; decoder-free DWD via --dwd-adapter + --sampler piflow --steps 4 --shift 12/3.",
        "source": "https://huggingface.co/Lakonik/pi-H3",
        "target": "diffusion_models", "filename": "pi_h3_1_5.safetensors",
    },
    "viggle_remake_int4": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "ref2v", "v2v"],
        "min_vram_gb": 3, "quant": "int4/w4a8", "approx_gb": 11.8, "size_is_estimate": True,
        "license": "BUSL-1.1 + Viggle model card", "commercial": "conditional",
        "license_notes": "Viggle-Remake INT4/W4A8, 34-43% less VRAM; same engine as H3 INT4.",
        "source": "https://huggingface.co/sfumato-ai/Viggle-Remake-INT4",
        "target": "diffusion_models", "filename": "viggle_remake_int4.safetensors",
    },
    "viggle_remake_nvfp4": {
        "engine": "tela", "family": "video", "tasks": ["t2v", "i2v", "ref2v", "v2v"],
        "min_vram_gb": 6, "quant": "nvfp4", "approx_gb": 12.8, "size_is_estimate": True,
        "license": "BUSL-1.1 + Viggle model card", "commercial": "conditional",
        "license_notes": "Blackwell (sm_120/121) only.",
        "source": "https://huggingface.co/sfumato-ai/Viggle-Remake-NVFP4",
        "target": "diffusion_models", "filename": "viggle_remake_nvfp4.safetensors",
    },
    "ideogram_46_bf16": {
        "engine": "tela", "family": "image", "tasks": ["t2i", "i2i", "image-edit"],
        "min_vram_gb": 8, "quant": "bf16", "approx_gb": 18.0, "size_is_estimate": True,
        "license": "Ideogram model card", "commercial": "conditional",
        "license_notes": "BF16 variant for --quant dit=bf16; int8_convrot stays the default.",
        "source": "https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy",
        "target": "diffusion_models", "filename": "ideogram_4.6_bf16.safetensors",
    },
    # ---- Tela supporting assets (encoders / control / latent upscaler) ----
    "qwen3vl_32b_h3_int4": {
        "engine": "tela", "family":"text-encoder", "tasks": ["text-encoder"],
        "min_vram_gb": 0, "quant": "int4", "approx_gb": 18.0, "size_is_estimate": True,
        "license": "model card", "commercial": "conditional",
        "license_notes": "H3 32B text encoder, INT4; already present on remote Tela models root.",
        "source": "https://huggingface.co/sfumato-ai/MiniMax-H3-INT4",
        "target": "text_encoders", "filename": "qwen3vl_32b_minimax_h3_int4.safetensors",
    },
    "flux2_vae": {
        "engine": "tela", "family": "vae", "tasks": ["vae"],
        "min_vram_gb": 0, "quant": "fp16", "approx_gb": 0.336, "size_is_estimate": False,
        "license": "Ideogram 4.6 model card", "commercial": "conditional",
        "license_notes": "Required by Ideogram 4.6 T2I/editing; place in vae/.",
        "source": "https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy",
        "target": "vae", "filename": "flux2-vae.safetensors",
    },
    "qwen3vl_2b_plato_key": {
        "engine": "tela", "family": "plato-key", "tasks": ["text-encoder"],
        "min_vram_gb": 0, "quant": "ridge-affine", "approx_gb": 0.042, "size_is_estimate": False,
        "license": "tela-showcase dataset", "commercial": "conditional",
        "license_notes": "42MB affine key: 2B encoder emulates H3 32B; pair with --text-encoder Qwen3-VL-2B-Instruct.",
        "source": "https://huggingface.co/sfumato-ai/tela-showcase",
        "target": "plato_keys", "filename": "qwen3vl_2b_to_h3_32b_ridge.safetensors",
        "repo_path": "plato-keys/keys/qwen3vl_2b_to_h3_32b_ridge.safetensors",
        "repo_type": "dataset",
    },
    "ostris_h3_image_vae": {
        "engine": "tela", "family": "vae", "tasks": ["vae"],
        "min_vram_gb": 0, "quant": "fp16", "approx_gb": 1.17, "size_is_estimate": False,
        "license": "ostris model card", "commercial": "conditional",
        "license_notes": "Drops the 16px patch seam of the stock 2D ViT VAE; place in vae/.",
        "source": "https://huggingface.co/ostris/ostris_h3_image_vae",
        "target": "vae", "filename": "ostris_h3_image_vae_fp16.safetensors",
        "repo_path": "ostris_h3_image_vae_fp16.safetensors",
    },
    "qwen3vl_8b_h3_int8": {
        "engine": "tela", "family": "text-encoder", "tasks": ["text-encoder"],
        "min_vram_gb": 0, "quant": "int8-convrot", "approx_gb": 8.0, "size_is_estimate": True,
        "license": "model card", "commercial": "conditional",
        "license_notes": "Smaller H3 encoder; pair with a calibrated --plato-key for 2B/4B/8B.",
        "source": "https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy",
        "target": "text_encoders", "filename": "qwen3vl_8b_int8_convrot.safetensors",
    },
    "h3_controlnet_union_v2": {
        "engine": "tela", "family": "control", "tasks": ["control"],
        "min_vram_gb": 0, "quant": "int8-convrot", "approx_gb": 2.5, "size_is_estimate": True,
        "license": "model card", "commercial": "conditional",
        "license_notes": "MiniMax-H3 Fun ControlNet-Union v2 (Depth/Pose/Canny); bare name resolves in model_patches/.",
        "source": "https://huggingface.co/MiniMaxAI/MiniMax-H3",
        "target": "model_patches", "filename": "minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors",
    },
    "taomate_refvsr": {
        "engine": "tela", "family": "upscale", "tasks": ["upscale", "ref-guided-upscale"],
        "min_vram_gb": 12, "quant": "int8-convrot", "approx_gb": 4.0, "size_is_estimate": True,
        "license": "TaoLiveAIGC model card", "commercial": "conditional",
        "license_notes": "2K reference-guided latent upscaler via --latent-upscaler upsampler.safetensors:x2; auto-detected.",
        "source": "https://huggingface.co/TaoLiveAIGC/TaoMate-RefVSR",
        "target": "latent_upscale_models", "filename": "upsampler.safetensors",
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


# ---------------------------------------------------------------- fine-tunes
# Each LoRA is a reusable "effect". `mode` is the Tela fold/branch suffix:
#   fold   -> INT8 / BF16 checkpoints (weights folded into the base)
#   branch -> INT4 / NVFP4 checkpoints (kept as a separate low-bit branch)
#   auto   -> choose fold/branch from the checkpoint's quant at build time.
LORA_DB: dict[str, dict] = {
    "h3_speed_slider": {
        "family": "h3", "effects": ["motion", "speed", "camera-dynamics"],
        "strength": 0.8, "mode": "auto", "target": "loras",
        "filename": "H3_speed_slider_1.1.safetensors",
        "source": "https://huggingface.co/sfumato-ai/tela-showcase",
        "note": "运动/镜头速度滑杆；已在本机 ComfyUI loras 中发现。",
    },
    "h3_combat_v2": {
        "family": "h3", "effects": ["action", "combat", "dynamic"],
        "strength": 0.7, "mode": "auto", "target": "loras",
        "filename": "H3_Combat_V2.safetensors", "source": "local",
        "note": "打斗/动作场面；已在本机发现。",
    },
    "h3_motion_repair_v2": {
        "family": "h3", "effects": ["motion", "repair", "artifact-fix"],
        "strength": 0.6, "mode": "auto", "target": "loras",
        "filename": "Motion_Repair_V2.safetensors", "source": "local",
        "note": "运动修复/伪影抑制；已在本机发现。",
    },
    "h3_fl2v_turbo_4step": {
        "family": "h3", "effects": ["turbo", "4-step", "flf2v", "speed"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "minimax_h3_fl2v_turbo_4step_v1.2_768p_comfyui_bf16.safetensors",
        "source": "local", "note": "首尾帧 4 步 turbo；配 --sampler lcm / --knots；已在本机发现。",
    },
    "h3_turbo_v4": {
        "family": "h3", "effects": ["turbo", "distill", "speed"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "minimax_h3_turbo_v4_step600_ema.safetensors", "source": "local",
        "note": "通用 turbo 蒸馏；已在本机发现。",
    },
    "h3_dmades_v4": {
        "family": "h3", "effects": ["style", "detail", "cinematic"],
        "strength": 0.6, "mode": "auto", "target": "loras",
        "filename": "minimax_h3_dmad_full_dareties_v4_step600_comfy.safetensors",
        "source": "local", "note": "风格/质感增强；已在本机发现。",
    },
    "moss_image_edit": {
        "family": "h3-image", "effects": ["image-edit", "instruction", "portrait"],
        "strength": 0.8, "mode": "auto", "target": "loras",
        "filename": "moss_image_edit_lora_rank_64_bf16.safetensors", "source": "local",
        "note": "H3-Image 指令编辑；已在本机发现。",
    },
    "pika_h3_flex_ref2va": {
        "family": "h3", "effects": ["reference", "flex-ref", "consistency"],
        "strength": 1.0, "mode": "fold", "target": "loras",
        "filename": "pika_h3_flex_ref2va_v1_bf16.safetensors",
        "source": "https://huggingface.co/sfumato-ai/tela-showcase",
        "note": "Flexible reference 融合（README 多参考示例默认 LoRA）。",
    },
    "mmh3_realism_slider": {
        "family": "h3", "effects": ["realism", "photographic", "quality"],
        "strength": 0.8, "mode": "fold", "target": "loras",
        "filename": "MMH3-RealismSlider-V1.safetensors",
        "source": "https://huggingface.co/sfumato-ai/tela-showcase",
        "note": "写实度滑杆；README 3GB 单遍渲染示例使用。",
    },
    "pi_h3_4step_adapter": {
        "family": "pi-h3", "effects": ["turbo", "4-step", "decoder-free"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "pi_h3_1_5_4step_adapter.safetensors",
        "source": "https://huggingface.co/Lakonik/pi-H3",
        "note": "pi-H3 DWD，配 --sampler piflow --steps 4 --shift 12/3；可省去 2.4B 视频 VAE。",
    },
    "wan22_lightning_4step": {
        "family": "wan", "effects": ["turbo", "4-step", "speed"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "wan2.2_lightning_4step.safetensors",
        "source": "https://huggingface.co/Wan-AI",
        "note": "Wan 2.2 4-step lightning；4 步 CFG 1，关闭时用 20 步 CFG 3.5。",
    },
    "ideogram_magic_prompt": {
        "family": "ideogram", "effects": ["prompt-enhance", "typography", "caption"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors",
        "source": "https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy",
        "note": "把短提示扩成 Ideogram 4.6 的详细 JSON caption；ComfyUI 文本编码器节点使用。",
    },
    "flux_kontext": {
        "family": "flux", "effects": ["image-edit", "instruction", "consistency"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "flux-kontext.safetensors",
        "source": "https://huggingface.co/black-forest-labs",
        "note": "FLUX Kontext 指令编辑；IPAdapter 已停更，新工作流优先。",
    },
    # ---- ModelScope 社区视频微调（ComfyUI 侧；Wan/LTX 用 LoraLoaderModelOnly）----
    "wan22_moviigen": {
        "family": "wan", "effects": ["电影质感", "电影感", "cinematic", "photography", "写实摄影", "质感"],
        "strength": 0.5, "mode": "auto", "target": "loras",
        "filename": "Wan21_T2V_14B_MoviiGen_lora_rank32_fp16.safetensors",
        "source": "https://www.modelscope.cn/models/adamshuo/Wan2.2-MoviiGen-LoRA",
        "trigger": "", "comfy_nodes": ["ComfyUI-WanVideoWrapper"],
        "note": "VACE 鸡尾酒套装之一；CFG 2、权重 0.5、配 CausVid/AccVid/DetailEnhancer 可 10 步出片。Apache-2.0。",
    },
    "wan22_accvid_10step": {
        "family": "wan", "effects": ["加速", "10步", "turbo", "speed", "distill"],
        "strength": 0.5, "mode": "auto", "target": "loras",
        "filename": "Wan21_AccVid_T2V_14B_lora_rank32_fp16.safetensors",
        "source": "https://www.modelscope.cn/models/adamshuo/Wan2.2-AccVid-10Steps-LoRA",
        "trigger": "", "comfy_nodes": ["ComfyUI-WanVideoWrapper"],
        "note": "10 步加速 LoRA；CFG 2、权重 0.5；与 MoviiGen/CausVid/DetailEnhancer 叠加。Apache-2.0。",
    },
    "wan22_camera_pushin": {
        "family": "wan", "effects": ["推镜", "运镜", "camera", "push-in", "镜头", "推进"],
        "strength": 0.8, "mode": "auto", "target": "loras",
        "filename": "motionpushin-v5-wan-i2v-14b-720p-400.safetensors",
        "source": "https://www.modelscope.cn/models/lovis93/Motion-Lora-Camera-Push-In-Wan-14B-720p-I2V",
        "trigger": "Push-in camera", "comfy_nodes": ["ComfyUI-WanVideoWrapper"],
        "note": "I2V 720p 推近运镜；100 段真实航拍训练，触发词必须写进 prompt。Apache-2.0。",
    },
    "ltx25_cinemagraph": {
        "family": "ltx", "effects": ["循环动图", "cinemagraph", "局部动", "静态相机", "loop"],
        "strength": 1.1, "mode": "auto", "target": "loras",
        "filename": "ltx-2.5-22b-lora-cinemagraph-0.9.safetensors",
        "source": "https://www.modelscope.cn/models/Lightricks/LTX-2.5-22b-LoRA-Cinemagraph",
        "trigger": "CINEMAGRAPH_MOTION", "comfy_nodes": ["ComfyUI-LTXVideo"],
        "note": "只让局部动（水/霓虹/雨/反光）其余冻结；30 步、CFG 4、STG v=1.0@block29；权重 1.0–1.2。LTX 社区许可。",
    },
    "h3_world_control": {
        "family": "h3", "effects": ["角色控制", "相机控制", "h3-world", "WASD", "交互", "控制"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "step-10000.safetensors",
        "source": "https://www.modelscope.cn/models/DANNY621/H3-World",
        "trigger": "W/A/S/D 角色移动, I/J/K/L 相机, F 快速相机",
        "comfy_nodes": [],
        "note": "MiniMax-H3 交互式世界模型轻量 LoRA（0.199% 参数/8k 数据）；用文本指令控制角色与相机运动。",
    },
    "wan22_chibi_boy_high": {
        "family": "wan", "effects": ["Q版", "chibi", "卡通角色", "角色"],
        "strength": 0.7, "mode": "auto", "target": "loras",
        "filename": "Wan2_2-chibi-boy_high_noise.safetensors",
        "source": "https://www.modelscope.cn/models/mailzwj/Wan2.2-Chibi-boy",
        "trigger": "hs_boy, a 3d rendering", "pair": "wan22_chibi_boy_low",
        "comfy_nodes": ["ComfyUI-WanVideoWrapper"],
        "note": "Wan 2.2 A14B 高噪声专家；必须与 low_noise 成对加载。推荐权重 0.4–1。Apache-2.0。",
    },
    "wan22_chibi_boy_low": {
        "family": "wan", "effects": ["Q版", "chibi", "卡通角色", "角色"],
        "strength": 0.7, "mode": "auto", "target": "loras",
        "filename": "Wan2_2-chibi-boy_low_noise.safetensors",
        "source": "https://www.modelscope.cn/models/mailzwj/Wan2.2-Chibi-boy",
        "trigger": "hs_boy, a 3d rendering", "pair": "wan22_chibi_boy_high",
        "comfy_nodes": ["ComfyUI-WanVideoWrapper"],
        "note": "Wan 2.2 A14B 低噪声专家；与 high_noise 成对加载。Apache-2.0。",
    },
    "wan22_sanguo_high": {
        "family": "wan", "effects": ["三国", "sanguo", "CG角色", "古风", "角色"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "Wan2_2-sanguo_high_noise.safetensors",
        "source": "https://www.modelscope.cn/models/mailzwj/Wan_2_2-sanguo",
        "trigger": "sanguo, 3D illustration style", "pair": "wan22_sanguo_low",
        "comfy_nodes": ["ComfyUI-WanVideoWrapper"],
        "note": "三国人物 CG 风格；高噪声专家，与 low_noise 成对。推荐权重 1。Apache-2.0。",
    },
    "wan22_sanguo_low": {
        "family": "wan", "effects": ["三国", "sanguo", "CG角色", "古风", "角色"],
        "strength": 1.0, "mode": "auto", "target": "loras",
        "filename": "Wan2_2-sanguo_low_noise.safetensors",
        "source": "https://www.modelscope.cn/models/mailzwj/Wan_2_2-sanguo",
        "trigger": "sanguo, 3D illustration style", "pair": "wan22_sanguo_high",
        "comfy_nodes": ["ComfyUI-WanVideoWrapper"],
        "note": "三国人物 CG 风格；低噪声专家，与 high_noise 成对。Apache-2.0。",
    },
    "ltx23_natural_camera": {
        "family": "ltx", "effects": ["自然运镜", "natural camera", "运镜", "镜头", "camera"],
        "strength": 0.8, "mode": "auto", "target": "loras",
        "filename": "ziran_c1-st3000.safetensors",
        "source": "https://www.modelscope.cn/models/z1596407/ziran",
        "trigger": "", "comfy_nodes": ["ComfyUI-LTXVideo"],
        "note": "LTX 2.3 自然运镜；仓库另有 st1000/st2000 检查点，本条取 st3000。Apache-2.0。",
    },
}

for _key, _lora in LORA_DB.items():
    _lora.setdefault("id", _key)

EFFECT_ALIASES = {
    "写实": "mmh3_realism_slider", "realism": "mmh3_realism_slider",
    "动作": "h3_combat_v2", "action": "h3_combat_v2",
    "打斗": "h3_combat_v2", "combat": "h3_combat_v2",
    "速度": "h3_speed_slider", "motion": "h3_speed_slider",
    "运动": "h3_speed_slider", "镜头": "h3_speed_slider",
    "修复": "h3_motion_repair_v2", "repair": "h3_motion_repair_v2",
    "turbo": "h3_fl2v_turbo_4step", "4步": "h3_fl2v_turbo_4step",
    "4-step": "h3_fl2v_turbo_4step", "加速": "h3_turbo_v4",
    "一致性": "pika_h3_flex_ref2va", "reference": "pika_h3_flex_ref2va",
    "参考": "pika_h3_flex_ref2va", "编辑": "moss_image_edit",
    "image-edit": "moss_image_edit",     "风格": "h3_dmades_v4",
    "style": "h3_dmades_v4", "质感": "h3_dmades_v4",
    # ModelScope 视频效果
    "电影感": "wan22_moviigen", "cinematic": "wan22_moviigen",
    "摄影": "wan22_moviigen", "photography": "wan22_moviigen",
    "推镜": "wan22_camera_pushin", "push-in": "wan22_camera_pushin",
    "推进": "wan22_camera_pushin", "camera": "wan22_camera_pushin",
    "循环": "ltx25_cinemagraph", "cinemagraph": "ltx25_cinemagraph",
    "局部动": "ltx25_cinemagraph", "loop": "ltx25_cinemagraph",
    "角色控制": "h3_world_control", "相机控制": "h3_world_control",
    "交互": "h3_world_control", "h3-world": "h3_world_control",
    "q版": "wan22_chibi_boy_high", "chibi": "wan22_chibi_boy_high",
    "三国": "wan22_sanguo_high", "sanguo": "wan22_sanguo_high",
    "古风": "wan22_sanguo_high", "自然运镜": "ltx23_natural_camera",
    "10步": "wan22_accvid_10step",
}


def lora_for_effect(effect: str) -> list[dict]:
    """Resolve an effect keyword (zh/en) or exact LoRA id to specs."""
    e = (effect or "").strip().lower()
    if not e:
        return []
    if e in LORA_DB:
        return [dict(LORA_DB[e])]
    canonical = EFFECT_ALIASES.get(e)
    if canonical:
        return [dict(LORA_DB[canonical])]
    out = []
    for spec in LORA_DB.values():
        if any(e == t.lower() or e in t.lower() for t in spec["effects"]):
            out.append(dict(spec))
    return out


def expand_lora_set(ids: list[str]) -> list[str]:
    """Include paired Wan 2.2 high/low-noise experts, preserving order."""
    out: list[str] = []
    for i in ids:
        if i not in out:
            out.append(i)
        pair = (LORA_DB.get(i) or {}).get("pair")
        if pair and pair not in out:
            out.append(pair)
    return out


def lora_flag(lora_id: str, *, quant: str | None = None,
              strength: float | None = None) -> str | None:
    """Build the Tela `--lora` value: filename:strength:fold|branch."""
    spec = LORA_DB.get(lora_id)
    if not spec:
        return None
    q = (quant or "").lower()
    low_bit = ("int4" in q or "nvfp4" in q or "w4a8" in q)
    mode = spec["mode"]
    # Tela golden rule: 4-bit checkpoints keep LoRAs as a separate low-bit branch,
    # even for adapters whose default is :fold on INT8/BF16.
    if low_bit:
        mode = "branch"
    elif mode == "auto":
        mode = "fold"
    st = spec["strength"] if strength is None else strength
    return f"{spec['filename']}:{st}:{mode}"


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
