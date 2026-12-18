# 环境探测与模型映射（environment）

## 1. 探测契约

`scripts/detect_env.py` 是**只读**的（唯一写入是 `data/env.json`）：
- OS/arch/python、ffmpeg/ffprobe/ssh/scp/curl/nvidia-smi/nvcc/tela/comfyui 是否在 PATH
- `nvidia-smi --query-gpu=name,memory.total,driver_version` → GPU 名/显存/驱动；CUDA 版本优先 `nvcc`，回退 `nvidia-smi` 头部
- sm 架构由 GPU 名推断：T4/20系→75，30系→86，40系→89，50系/RTX PRO 6000→120，A100/H100→80
- RAM（macOS `sysctl hw.memsize` / Linux `/proc/meminfo`）、磁盘可用（`shutil.disk_usage`）
- 模型根：`$TELA_MODELS`（默认 `~/.tela/models`）、`$COMFYUI_MODELS`（默认 `~/ComfyUI/models`）
- Tela 已装则跑 `tela doctor --json`
- 远端 TCP 探测用 socket（超时 2s），SSH 用 `BatchMode=yes` + `ConnectTimeout=5`，不会挂起、不会弹密码
- 缓存 TTL 24h；`--refresh` 强制重探，`--cached` 复用新鲜缓存，`--no-remote` 跳过远端

失败一律记 `{ok:false, reason}` 而非抛异常，便于 skill 如实报告「无 GPU / 无凭据」。

## 2. VRAM / RAM → 模型映射（决策表）

| VRAM | Tela | ComfyUI 视频 | ComfyUI 图像 | 超分 |
|---|---|---|---|---|
| 无 CUDA GPU | 不可用 | 不可用 | 不可用 | 不可用；仅规划/ffmpeg/热点 |
| 3–8GB | INT4/INT8 + `--vram-budget` | Wan 2.2 GGUF / 5B | FLUX 3 Klein INT8 | ReCaVSR / SeedVR2 3B Int8 |
| 8–16GB | H3 int4 | HunyuanVideo 1.5（8.3B/14GB）、Wan 2.2 | FLUX 3 Klein | SeedVR2 3B/7B Int8 |
| 16–24GB | MiniMax H3 int4（~20GB） | Wan 2.2 full、LTX-2.5 | FLUX3 full | SeedVR2 7B |
| 24–48GB | H3 更大量化、long-video | LTX-2.5 4K multishot | FLUX3 + style refs | RelayVSR（H3 闪烁）、SeedVR2 7B |
| 48–96GB | 全家桶 + batch | 4K/8K tiled | all | LTX Tiled Fusion |

**硬门控**：Tela 需 CUDA ≥12.8 且 sm ∈ {75,86,89,120,121}；CUDA <12.8 时 Tela 不可用，仅 ComfyUI 路径。
叠加许可门控（商用屏蔽非商用模型；警告地域与营收门槛）。

> 边界约定为半开区间 [3,8)、[8,16)、[16,24)、[24,48)、[48,96]：8GB 归 8–16 档，24GB 归 24–48 档。

## 3. 三档部署模式

1. **detect** — `detect_env.py`：仅探测。
2. **recommend（默认）** — `select_models.py` / `deploy.py`（无 `--apply`）：写 `deploy-plan.json` + 命令清单，**零系统改动、零下载**。
3. **apply** — `deploy.py --apply --confirm <token>`：真正安装/注册；多 GB 模型还需 `--download-models` 二次确认。

`deploy-plan.json` 的 `verdict` 为 `blocked` 时列出 `blockers[]`（无 GPU / CUDA 过低 / 磁盘不足 / 许可冲突），
apply 会据此中止，不会带病部署。

## 4. env.json 结构

见 `references/schemas.md` 第 4 节。核心字段：`gpu{name,vram_gb,sm}`、`cuda`、`ram_gb`、`disk_free_gb`、
`caps{tela,comfyui,ffmpeg,ssh,...}`、`models{tela_root,comfy_root}`、`remote{reachable,auth,user,claude_skills}`。

## 5. 诚实性约束

- 本机当前环境（2026-12-18 探测）：macOS arm64、无 NVIDIA GPU、无 CUDA、已装 ffmpeg/ffprobe/ssh/curl、
  无 tela/ComfyUI；192.168.1.19:22 可达但无可用 SSH 密钥。
- 因此**本机只能做规划/剪辑/热点，不能本地生成**；远端部署需用户提供 SSH 凭据。
- skill 在任何情况下不得谎报「已部署」「已生成」。
