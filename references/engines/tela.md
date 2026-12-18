# Tela 引擎参考（sfumato-ai/tela，v0.5.24）

零 Python、单二进制 C++20/CUDA 推理引擎。定位：**Agents do not connect nodes with wires. They run code.**

## 1. 硬件与安装

- GPU：NVIDIA RTX 20/30/40/50（sm_75 Turing/T4、sm_86 Ampere、sm_89 Ada、sm_120/121 Blackwell）。**sm_80/A100 不支持**。
- CUDA ≥12.8；需 `ffmpeg` + `ffprobe`。VRAM 3–96GB；全 54B 栈可压到 ~2.82GiB VRAM / 3.57GiB host RAM。
- 安装：
  ```bash
  curl -fsSL https://raw.githubusercontent.com/sfumato-ai/tela/main/install.sh | sh
  tela --version && tela doctor --json
  ```
  Windows：`irm https://raw.githubusercontent.com/sfumato-ai/tela/main/install.ps1 | iex`
- 安装器装 sm_86/89/120 fatbin；Turing/T4 需源码编译 `-DCMAKE_CUDA_ARCHITECTURES=75` 或 `native`。
- 许可 BUSL-1.1：个人/学术/评估/营收 <$1M 商用免费；托管 API、custom kernels、≥$1M 需商业许可；每版本 4 年后转 Apache-2.0。

## 2. 五个子命令

| 命令 | 用途 |
|---|---|
| `tela render [flags]` | 生成静图/视频/批次(`--guides list.txt`)/故事板(`--shots @board.json`) |
| `tela refmod --ref <path>[:size] ... -o <name\|path>` | 预编码参考为可复用 `.safetensors` latent |
| `tela serve [--listen 127.0.0.1:8765] [--api-key <key>] [render-defaults]` | 常驻 HTTP/JSON（OpenAI 兼容 `/v1/*`）；启用 auth 时传 `Authorization: Bearer <key>` 或 `x-api-key` |
| `tela doctor [--json] [--device N] [--models dir]` | 校验 GPU 架构、VRAM/RAM、模型根、缓存、ffmpeg/ffprobe |
| `tela quantize --in <ckpt> -o <out.safetensors> [--format int4\|nvfp4]` | 导出量化 checkpoint |

## 3. render 通用 flags（构造命令时只用这里列出的）

**核心**：`--checkpoint <file>` / `--preset <name>`（都省略则自动加载 `presets/default.txt`）、`--prompt <text|@/abs/file>`、`--size <WxH|Xmp>`（32 的倍数）、`--frames <N>`（静图=1）、`-o <path>` / `--name <tmpl>`、`--seed <N|-1>`（默认 0，-1 随机）。

**精度/加速**：`--quant dit=int8|bf16|w4a8|nvfp4|nvfp4a8`、`--quant text=int8|w4a8|nvfp4a8`、`--quant attn=fp8|int8|fp4`、`--quant vae-video-dec=int8`；`--spark on|off`（长视频/高分辨图稀疏注意力）、`--spectral on|speed`、`--step-cache liteca`、`--sampler euler`、`--steps N` 或 `--knots csv`（**互斥，不可同传**）、`--shift V/A`、`--guidance`、`--slg`。

**显存/内存**：`--vram-budget 3gb|8gb|13.5gb`、`--ram-budget 16gb`、`--spill-dir`、`--gpu-limit`。

**输入/参考**：`-i/--input/--ref <path[:size][:w<spec>]>`（可重复）、`--canvas`、`--mask mask.png:feather=20`、`--denoise`、`--snapback on|off`（Ideogram 背景保持）、`--facefix`、`--diff-diffusion`。

**LoRA/控制**：`--lora <file[:strength[:fold|branch|ref]]|none>`（可重复；INT8/BF16 用 `:fold`，INT4/NVFP4 用 `:branch`，`:ref` 参考行分支）、`--controlnet <file[:strength[:start[:end]]]|off|none>`（在 `model_patches/`）、`--control <image|video|off|none>`、`--text-encoder <path>`、`--plato-key <path>`（小编码器配对校准 key）、`--vae <path>`。

**音视频**：`--audio forced|generate|none|<path>[:<start>-<end>]`（支持 `0.4s-2.8s` / `400ms-2800ms` 对白锁定）、`--dub video|off`（`-c:v copy` 无损配音）、`--extend <clip>[:<frames>][:at=<idx>][:no-audio][:soft]`。

**超分**：`--upscaler relayvsr|relayvsr-x4|seedvr2|seedvr2-7b|<path>[:x<f>][:quant=int8|bf16][:vae=<p>][:detail=][:interval=][:color-fix=][:batch=][:overlap=][:tile=]`；`--latent-upscaler upsampler.safetensors:x2`。
`--upscaler` 单独使用时省略 `--checkpoint`/`--prompt`，保留原帧率与音频。

**输出**：`--video-codec libx264|h264_nvenc|auto`、`--video-preset`、`--metadata embed|sidecar|none`、`--from <file>`（1:1 复现渲染）、`--offline`（禁止远程下载）。`--preview` 默认 auto，**不要关**。

## 4. 模型根目录与查找顺序

1. `--models <dir>`（严格单根，禁用 fallback）
2. `$TELA_MODELS`（默认 `~/.tela/models`，**唯一写入目标**）
3. `$COMFYUI_MODELS`（自动发现 `~/ComfyUI/models`，只读 fallback；`COMFYUI_MODELS=off` 禁用）
4. 显式绝对路径直接加载

预期子目录：`diffusion_models/`、`text_encoders/`、`vae/`、`loras/`、`model_patches/`、`refmods/`、`plato_keys/`。
模型 flag 支持直接 URL（HuggingFace `hf://owner/repo@rev/path`、Civitai），下载一次进 `<models>/<folder>/<filename>` 并缓存。

预校准权重：`sfumato-ai/MiniMax-H3-INT4`（11.8GB W4A8）、`sfumato-ai/MiniMax-H3-NVFP4`（12.8GB）、`ideogram-ai/Ideogram-4.6-dev-Comfy`、`ostris/ostris_h3_image_vae`。

## 5. Golden rules

1. **先读模型指南 + 任务 playbook**（Tela 自带 `skills/tela/models/<m>.md` 与 `tasks/<t>.md`）再写命令。
2. **保持 HUD**：不要 `--preview off`。
3. **陌生机器先 `tela doctor`**。
4. **默认 INT8**（`--quant dit=int8 --quant text=int8`），LoRA 模式匹配 checkpoint 精度；4-bit 需 `:branch`。
5. **尊重几何与非覆盖**：WxH 为 32 的正倍数；已有 `-o` 自动加 `name_00001.ext`，除非 `TELA_OVERWRITE=1`。
6. **`--steps` 与 `--knots` 互斥**。

## 6. 常用命令模板

```bash
# 文生图（Ideogram 4.6）
tela render --checkpoint ideogram_4.6_int8_convrot.safetensors --steps 12 --seed 42 \
  --prompt '...' -o poster.png

# 单参考编辑（零掩码换装）
tela render --checkpoint ideogram_4.6_int8_convrot.safetensors \
  --ref photo.png --snapback on --steps 12 --seed 42 --prompt '...' -o edit.png

# 多参考融合
tela render --checkpoint ideogram_4.6_int8_convrot.safetensors \
  --ref subject.png --ref outfit.png --ref scene.png --size 1024x1280 --snapback off \
  --prompt '...' -o fusion.png

# 文/图生视频 + 音频（MiniMax H3，低显存）
tela render --quant dit=int8 --quant text=int8 --vram-budget 8gb \
  --ref sheet.png --frames 81 --size 640x1120 --audio forced --prompt @prompt.txt -o clip.mp4

# 视频超分（保留音频/FPS）
tela render -i clip.mp4 --upscaler relayvsr -o clip_2x.mp4
tela render -i clip.mp4 --upscaler seedvr2-7b -o clip_sr.mp4

# 生成 + 超分一条龙（3GB 显存）
tela render --checkpoint minimax_h3_image_pruned_int8_convrot.safetensors \
  --quant dit=int8 --quant text=int8 --vram-budget 3gb --frames 1 --size 1024x1376 \
  --prompt @prompt.txt --upscaler relayvsr -o out_2x.png

# 旁白配音（无损视频流）
tela render -i clip.mp4 --dub video --audio voice.wav -o dubbed.mp4

# 常驻服务（agent 调用）
tela serve --listen 127.0.0.1:8765 --api-key "$TELA_API_KEY"
```

## 7. serve HTTP

OpenAI 兼容 `/v1/*`，热 Qwen3-VL KV prefix cache。已知端点 `/v1/images/edits`（Ideogram 掩码编辑/img2img）；其余 render/upscale 任务经 `/v1/*` 暴露，具体 schema 以本地 `docs/cli.md` 与 `/openapi.json` 为准。`tela serve` 不会在 HTTP 请求时下载远程模型。
