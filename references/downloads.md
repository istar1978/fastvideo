# 模型下载指南（hf-mirror / ModelScope）

## 0. 为什么需要镜像

实测（2026-12-19）：

| 端点 | 本机 macOS | 远端 192.168.1.19 |
|---|---|---|
| `https://huggingface.co` | **超时（000）** | 常被阻断 |
| `https://hf-mirror.com` | HTTP 200 | HTTP 200 |
| `https://www.modelscope.cn` | HTTP 200 | HTTP 200 |

**授权仓库**：`ideogram-ai/Ideogram-4.6-dev-Comfy` 在 HF 上是 gated（需接受许可 + token），
hf-mirror 同样返回「restricted / not in authorized list」；但 ModelScope 同名仓库开放，
`curl -r 0-1023 .../resolve/master/vae/flux2-vae.safetensors` 返回 206。这种情况一律用
`--source modelscope`，不要尝试把 HF token 交给镜像站。

所以**默认走 hf-mirror**，ModelScope 作为备选。绝不默认直连 huggingface.co。

## 1. 先探测

```bash
python3 {baseDir}/scripts/fetch_model.py --probe
python3 {baseDir}/scripts/fetch_model.py --list
```

`--list` 列出 `MODEL_DB` 全部模型与 `LORA_DB` 全部微调效果。

## 2. 下载单个模型（默认 dry-run）

```bash
# 查看会执行什么，不下载
python3 {baseDir}/scripts/fetch_model.py --id minimax_h3_int4 --source hf-mirror

# 真正下载（自动断点续传，绝不覆盖已存在文件）
python3 {baseDir}/scripts/fetch_model.py --id minimax_h3_int4 --source hf-mirror --execute

# 指定模型根目录（默认读 $TELA_MODELS / $COMFYUI_MODELS）
python3 {baseDir}/scripts/fetch_model.py --id ideogram_46_int8 \
  --root "D:/av-studio/models/tela" --execute

# ModelScope 源（如 HF repo 在 MS 上不同名，可 --modelscope-repo 覆盖）
python3 {baseDir}/scripts/fetch_model.py --id wan22 --source modelscope \
  --modelscope-repo Wan-AI/Wan2.2-I2V-A14B --execute

# 校验 sha256
python3 {baseDir}/scripts/fetch_model.py --id seedvr2_3b_int8 \
  --sha256 <64hex> --execute
```

下载记录追加到 `data/downloads.jsonl`（id、源、repo、目标路径、字节数、sha256、命令）。

## 3. 落盘位置

`<root>/<target>/<filename>`，其中 `target` 由模型类型决定：

| target | 内容 |
|---|---|
| `diffusion_models/` | DiT / 主权重 |
| `text_encoders/` | Qwen3-VL 等编码器 |
| `vae/` | 视频/图像/音频 VAE |
| `loras/` | 微调效果 |
| `model_patches/` | ControlNet |
| `plato_keys/` | 小编码器校准 key |
| `latent_upscale_models/` | TaoMate-RefVSR 等 latent 超分 |

远端已用 junction 统一：`D:\av-studio\models\tela` → `D:\tela\models`，
`D:\av-studio\models\comfy` → ComfyUI 模型根。下载到 junction 路径即落到真实目录。

## 4. 已知 repo 映射（ModelScope 与 HF 不同名）

| 模型 id | HF repo | ModelScope repo |
|---|---|---|
| minimax_h3_int4 | sfumato-ai/MiniMax-H3-INT4 | sfumato-ai/MiniMax-H3-INT4 |
| minimax_h3_ref2va_int8 | Comfy-Org/MiniMax-H3 | Comfy-Org/MiniMax-H3 |
| ideogram_46_int8 | ideogram-ai/Ideogram-4.6-dev-Comfy | ideogram-ai/Ideogram-4.6-dev-Comfy |
| wan22 | Wan-AI | Wan-AI/Wan2.2-I2V-A14B |
| ltx25 | Lightricks | Lightricks/LTX-2.5 |
| seedvr2_3b_int8 | numz/ComfyUI-SeedVR2_VideoUpscaler | Comfy-Org/SeedVR2 |

映射表在 `scripts/fetch_model.py:MS_REPOS`，可用 `--modelscope-repo` 临时覆盖。

## 5. 许可与体积

- 下载前 `select_models.py` 会给出 `approx_download_gb` 与许可警告；商用项目自动屏蔽非商用模型。
- 磁盘需 ≥ 1.5× 计划体积；`deploy.py` 预检会拦截。
- 部分仓库（Ideogram 4.6 dev、H3）需先在模型卡接受许可并登录 `huggingface-cli login`。
- 绝不覆盖已有文件；加 `--force` 才覆盖（一般不需要）。

## 6. 批量部署

`deploy.py --apply --confirm <token> --download-models --source hf-mirror` 会对
`deploy-plan.json` 的每个 item 生成 hf-mirror 下载命令（经 `HF_ENDPOINT`），
远端经 SSH 执行。单独微调效果用 `fetch_model.py` 更精确。

## 7. 远端执行示例（通过密钥 SSH）

```bash
ssh -i ~/.orbstack/ssh/id_ed25519 -o IdentitiesOnly=yes zheng@192.168.1.19 \
  "D:/av-studio/runtime/python/python.exe D:/av-studio/skill/scripts/fetch_model.py --id h3_speed_slider --execute"
```

> 远端是 Windows / cmd.exe；路径用正斜杠，或用 base64 编码的 PowerShell 避免引号被 cmd 吞掉。
