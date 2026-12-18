# ComfyUI 引擎参考

ComfyUI 是节点图工作流引擎；本 skill 用它处理需要精细控制（controlnet / lora / GGUF / 多参考）的任务。
comparison：Tela 是单二进制命令行，快且 agent 友好；ComfyUI 是节点生态，灵活但冷启动慢。

## 1. HTTP API（标准核心端点）

ComfyUI 自带 HTTP 服务（默认 `http://127.0.0.1:8188`）。`comfy_run.py` 用标准库 urllib 调用：

| 方法 | 端点 | 用途 |
|---|---|---|
| GET | `/object_info` | 列出已装节点与输入 schema（探测能力、校验工作流） |
| POST | `/prompt` | 提交工作流。body: `{"prompt": <graph>, "client_id": "<uuid>"}` → `{"prompt_id": "...", "number": ...}` |
| GET | `/history/{prompt_id}` | 轮询状态；完成后含 `outputs`（按节点 id 分组的文件引用） |
| GET | `/view?filename=<f>&subfolder=<s>&type=output` | 取回产物文件 |
| POST | `/interrupt` / `/queue` | 中断 / 清空队列（谨慎） |
| GET | `/queue` | 队列状态 |

> 若部署在反向代理后且带 `/v1` 等前缀，用 `COMFY_BASE_URL` 覆盖；端点路径本身不变。
> 不要臆造 `/v1/prompt` 之类端点——这是 Tela 的 OpenAI 兼容接口，不是 ComfyUI 核心 API。

提交流水线：
1. `GET /object_info` → 确认工作流所需节点都在；缺节点则报「需安装节点包 X」。
2. `POST /prompt` → 拿 `prompt_id`。
3. 轮询 `GET /history/{prompt_id}` 直到出现该 id 且 `status.status_str == "success"`（或 error）。
4. 从 `outputs` 收集 `{filename, subfolder, type}`，用 `/view` 下载到项目 `renders/`。

## 2. 模型文件放置

`ComfyUI/models/` 下：
- `diffusion_models/`（或 `checkpoints/`）：DiT / UNet 权重
- `text_encoders/`：Qwen3-VL / Gemma / Mistral 等
- `vae/`
- `loras/`
- `controlnet/` / `model_patches/`

Tela 只读 fallback 到 `$COMFYUI_MODELS`，所以 ComfyUI 已下载的模型 Tela 可直接用，无需第二份。

## 3. 工作流模板（assets/comfy-workflows/）

本 skill 提供起点模板（需按 `/object_info` 实际节点校验后再用）：
- `wan22.json`：Wan 2.2 T2V/I2V；81 帧、20 步 CFG 3.5（或 lightning LoRA 4 步 CFG 1）
- `ltx25.json`：LTX-2.5 T2V/I2V/FLF2V/DFR，音画同步
- `flux3-klein.json`：FLUX 3 Image Klein T2I / 编辑
- `seedvr2.json`：SeedVR2 7B / 3B Int8 视频超分
- `ace-step.json`：ACE-Step 1.5 音乐
- `video-sr.json`：多超分模型切换（RelayVSR / ReCaVSR / Kandinsky）

官方模板来源：`https://github.com/Comfy-Org/workflow_templates`（Qwen-Image 2.1、SeedVR2、LTX-2.5 等）。
加载工作流时节点缺失通常是：非最新 nightly、启动时节点导入失败、Cloud 滞后于稳定版。

## 4. 节点包依赖速查

| 任务 | 需要的节点包 |
|---|---|
| Wan 高级功能 / 块交换 / 量化 | ComfyUI-WanVideoWrapper |
| 通用工具（Resize/Set/Get/Mask/VRAM Debug） | ComfyUI-KJNodes |
| Lora 加载 / 组旁路 | rgthree-comfy |
| 低显存 GGUF | ComfyUI-GGUF |
| 姿态/深度/边缘 | comfyui_controlnet_aux |
| 人脸/分割/细节 | ComfyUI Impact Pack |
| 视频读写/合成 | ComfyUI-VideoHelperSuite |
| SeedVR2 超分 | ComfyUI-SeedVR2_VideoUpscaler |
| 补帧 | ComfyUI-Frame-Interpolation |
| 视频配音 | ComfyUI-MMAudio |
| 抠图 | 1038lab/ComfyUI-RMBG |
| 节点管理 | ComfyUI Manager（pip 包，`--enable-manager`） |

## 5. 选型注意

- 同任务对比 Tela 与 ComfyUI 时用**同硬件/同权重/同设置**；厂商速度比（如 2.4–3.2×）是宣传口径。
- 4-bit 权重在复杂运动/几何上画质下降明显；默认 INT8/BF16，4-bit 仅用于小显存或简单运动。
- Tela 无法读取 ComfyUI 目录里的 FP16 VAE 时，不要强行指过去；用各自模型根里的匹配文件。
- ComfyUI 0.4x 与节点包版本不要同时升级（社区踩坑共识）。
