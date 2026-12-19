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
7. **Ideogram 4.6 不要强设 `--vram-budget 8gb`** — 实测 RTX 4060 Ti 16GB 上会卡死（进程存活但 GPU 1%、
   CPU 几乎不耗时）；去掉该 flag 让引擎自动规划后正常，peak VRAM 12GiB，12 步约 157s
   （文本编码 62s + DiT 8s + VAE 2s）。小显存机器再用 `--vram-budget 3gb/8gb`。
8. **绝不并发跑两个 `tela render`** — 16GB 卡上并发会让 `cuda_graph=OFF(streamed_blocks)`、
   `streamed_blocks=28~32/34`，DiT 从 8s 退化到 715~818s（约 100 倍慢）。一次只跑一个，
   批量用顺序脚本。日志里出现 `[tela:perf:warn] cuda_graph=OFF(streamed_blocks)` 即表示显存被抢占。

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

## 8. 进阶 flags（README 一手资料，构造命令时可用）

**LoRA / 微调**：`--lora <file[:strength[:fold|branch|ref]]|none>`（可重复）。
- `INT8/BF16` checkpoint 用 `:1.0:fold`；`INT4/NVFP4` 用 `:1.0:branch`。
- 多 LoRA 可叠加，例如 `--lora pika_h3_flex_ref2va_v1_bf16.safetensors:1.0:fold --lora MMH3-RealismSlider-V1.safetensors:1.0:fold`。
- `:ref` = 参考行分支；`--lora none` 清空（串接超分时避免继承 LoRA）。
- 效果词→文件解析见 `references/model-catalog.md` 第 8 节与 `scripts/lib/models.py:LORA_DB`。

**ControlNet**：`--controlnet <file[:strength[:start[:end]]]|off|none>` + `--control <image|video|off|none>`；
裸文件名从 `model_patches/` 解析，默认 `:1.0:0.0:1.0`。例：
```bash
tela render --quant dit=int8 --quant text=int8 --vram-budget 13.5gb \
  --controlnet minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors:1.0:0.0:1.0 \
  --control /abs/depth_guide.mp4 --ref /abs/character_sheet.png --frames 73 --size 640x1120 \
  --prompt @prompt.txt -o out_controlnet.mp4
```

**小编码器 + Plato Key**：`--text-encoder Qwen3-VL-2B-Instruct` + `--plato-key <file>`（裸名从 `plato_keys/` 解析）。可把 32B 编码质量压到 2B/4B/8B 显存，41–81MB affine key。自校准：`python3 tools/calibrate_plato_key.py --source Qwen/Qwen3-VL-4B-Instruct --target Qwen/Qwen3-VL-32B-Instruct --prompts-file prompts.txt --capture-token0-sink -o my_4b_plato_key.safetensors`。

**采样 / 调度**：`--sampler euler|lcm|piflow`、`--steps N` 与 `--knots csv` **互斥**；4-step 示例 `--sampler lcm --knots 1.0,0.972973,0.923077,0.8,0.571429,0.333333,0.0`；pi-H3 用 `--sampler piflow --steps 4 --shift 12/3` 并可加 `--dwd-adapter` 绕开 2.4B 视频 VAE。

**注意力 / 缓存**：`--spark on|off`、`--spark-topk 0.15`、`--spark-warmup 0.12`、`--step-cache liteca|tea`、`--step-cache-thresh 0.30`、`--spectral off|on|speed[:w@i,...]`、`--encode-cache off`。长视频 `--window-frames 141` + `--window-blend average|pin|warmup:4:5`。

**参考图 modifier**：`--ref path[:Mmp][:w<spec>][:prompt]`；`0.92mp` 限像素，`w0` / `w0-2` / `w0,2` 指定参考行角色；`:prompt` 只取构图不求风格。

** latent 超分**：`--latent-upscaler upsampler.safetensors:x2`（TaoMate-RefVSR），从 checkpoint 自动识别；常与 `--canvas clip.mp4 --ref sheet.png:0.92mp` 配合。

**其他**：`--first-frame`、`--image-vae auto`、`--metadata embed|sidecar|none`、`--video-codec libx264|h264_nvenc|auto`、`--offline`（禁远程下载）。

> ⚠️ **逐镜精确接续（实测）**：`--extend` 只给运动 context，**不保证第 0 帧 = 上一镜尾帧**；叠加
> `--ref <front.png>:match` 更会把首帧拉回正面参考姿势（每镜同开头）。要逐帧接续用
> `--first-frame <上一镜末帧.png>` 且续接镜不传正面 `:match` 参考。详见 `references/long-video-playbook.md` §8。

## 9. 模型查找顺序（与 README 对齐）

1. `--models <dir>`（严格单根，禁用 fallback）
2. `$TELA_MODELS`（默认 `~/.tela/models`，**唯一写入目标**）
3. `$COMFYUI_MODELS`（只读 fallback）
4. **HF Hub 缓存**：`$HF_HUB_CACHE` / `$HF_HOME/hub` / `~/.cache/huggingface/hub`
5. 显式绝对路径直接加载

预期子目录：`diffusion_models/`、`text_encoders/`、`vae/`、`loras/`、`model_patches/`、`plato_keys/`、`refmods/`、`latent_upscale_models/`。
模型 flag 支持 `hf://owner/repo@rev/path` 与 Civitai URL，下载一次进 `<models>/<folder>/` 并缓存。
