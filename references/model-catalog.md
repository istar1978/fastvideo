# 模型事实表（Tela + ComfyUI，2026-12）

> 本表是选型的唯一事实源。数据来自 2026-08 ~ 2026-12 的一手来源（comfy.org 官方模板、ComfyUI Wiki、模型卡、Tela README/skill）。
> **使用前请在 HuggingFace 模型卡复核许可与文件**——模型迭代极快（图像模型约每 9 周一代）。
> 许可只描述「输出能否商用」的常见口径，不构成法律意见。

## 1. 视频生成

| 模型 | 规模 | 显存门槛 | 音频 | 许可要点 | 本地/API | 适用 |
|---|---|---|---|---|---|---|
| **Wan 2.2** | 14B MoE（5B TI2V） | ~8–24GB（GGUF 更低） | 无 | **Apache 2.0，无地域/营收限制** | 本地 | 许可最安全、生态最大；T2V/I2V/FLF2V/Animate/S2V/Fun Control |
| **LTX-2.5** | ~22B | 16–32GB（INT8/FP8 起） | **原生音画同步** | LTX 社区许可，年营收 <$1000 万免费 | 本地 | 4K HDR、50fps、多镜头；T2V/I2V/FLF2V/DFR |
| **MiniMax H3** | 33B | 16–24GB（int4 ~20GB） | **视频+立体声同步** | 社区许可，**排除美/欧/英/韩**，营收 >$2000 万需授权 | 本地 | 最高画质、多参考素材、首尾帧 |
| **HunyuanVideo 1.5** | 8.3B | **14GB**（含 offload） | 无 | 腾讯社区许可，商用但排除欧盟/英/韩 | 本地 | 小显存 480p/720p，自带 480→720 / 720→1080 SR |
| **CogVideoX 1.5** | 5B | 24GB（可降） | 无 | 许可含禁用场景 | 本地 | 研究/旧工作流，仅 768p |
| **Mochi 1** | 10B | 24GB（优化后） | 无 | Apache 2.0 | 本地 | 纯 T2V 480p，运动质量研究 |
| **Wan 2.5 / 2.6 / 3.0** | — | — | 可带音频引导 | — | **仅 API** | 官方无开放权重；经 comfy.org Partner 节点 / WaveSpeed / DashScope |

Wan 2.2 参数：帧数取 `4n+1`（81 帧≈5s）；关 lightning LoRA 时 20 步 CFG 3.5，开 4-step lightning 时 4 步 CFG 1。

## 2. 图像生成

| 模型 | 规模 | 显存门槛 | 许可要点 | 特点 |
|---|---|---|---|---|
| **FLUX 3 Image Klein** | 5.6B | **8GB**（INT8/GGUF） | 营收 <$500 万免费商用 | 当前本地默认；T2I+指令编辑+多参考（≤10）；16 步；原生 4K；Qwen3-VL 4B 编码器 |
| **FLUX.2 Klein 4B** | 4B | ~4–8GB | **Apache 2.0，任何规模可商用** | 4 步出图，最快草图 |
| **FLUX.2 Klein 9B** | 9B | ~24GB | 非商用 | 质量更高但许可受限 |
| **FLUX.1 Dev** | 12B | ~16GB（FP8） | 非商用 | LoRA/ControlNet 生态最大 |
| **Qwen-Image 2.1** | 7B | ~8GB（GGUF Q4） | **Qwen Research License，仅非商用**，须标 "Built with Qwen" | 原生 2K、**RGBA 透明通道**、≤10 参考图、生成+编辑同权重；中文排版强 |
| **Qwen-Image-2512** | 20B | 较高 | **Apache 2.0** | 中文小字渲染出色，商用替代 2.1 |
| **Z-Image Turbo** | 6B | ~8–21GB | Apache 2.0 | 批量最快（4090 ~5s/张） |
| **Ideogram 4.6 dev**（Tela） | — | INT8 | 见模型卡 | Tela 原生 T2I + 多参考编辑 + `--snapback` 零掩码编辑 |

## 3. 视频超分 / 放大

| 模型 | 放大 | 显存门槛 | 许可 | 适用 |
|---|---|---|---|---|
| **SeedVR2 7B / 3B Int8** | ×2（可配） | 3B Int8 8GB；7B FP8 16GB | 开源 | **最主流**；保留帧率与音频；3B 任意长度，7B 模板限前 96 帧 |
| **RelayVSR / X2** | ×2 / ×4 | 较低 | 开源 | **专治 MiniMax H3 生成片段闪烁**；1 步关键帧 INT8-ConvRot Wan2.2-5B DiT |
| **ReCaVSR** | ×4（1 步） | **8GB**（int8 6.27GB） | 开源 | 一步去噪、流式解码，长片段吃时间不吃显存 |
| **LTX-2.5 Tiled Fusion** | 4K/8K | 24GB（4K） | LTX 社区许可 | 影视级全分辨率 V2V 精修；Refine/Restore IC-LoRA |
| **Kandinsky Video SR 2.0** | ×2/2.25/×4 | ~10.5GB | **MIT** | 许可安全，361 帧滑动窗口 |
| **HunyuanVideo 1.5 SR** | 720→1080 / 480→720 | 随基座 | 腾讯社区许可 | 工作流内勾选开启 |
| 传统 SwinIR / Real-ESRGAN / Ultimate SD Upscale | ×2–×4 | 低 | 多为开源 | 不接受「创造性重绘」的素材；先修伪影再放大 |

## 4. 音频生成

| 模型 | 类型 | 显存 | 许可要点 | 备注 |
|---|---|---|---|---|
| **ACE-Step 1.5**（2B/XL 4B） | 全曲/配乐 | 2B 10.4GB，XL 12.9GB | **MIT，输出可商用** | 10s–10min、50+ 语言；cover/repaint；turbo 8 步 |
| **MiniMax Music 3** | 全曲，≤5min | int8 编码器 | 营收 <$2000 万免费，须标 "MiniMax-Music3" | 8B 全局 LLM + 局部 + Flow Matching；32kHz 立体声 |
| **ACE Music v1 Flash** | 文生音乐，≤10min | 6.92GB INT8（8GB --staged） | 营收 <$50 万免费，服务型任何营收需许可 | 48kHz、30 语言 |
| **MMAudio** | 视频配音/音效 | 中 | 开源社区节点 | 与 Wan 2.2 后期配音常用 |
| **Stable Audio 3 Small** | 乐器/音效（无人声） | ~0.46–1.4B | 营收 <$100 万免费 | 无官方 ComfyUI 路线 |
| **Fish Audio Drama 3 / TTS** | 配音/TTS | — | 见模型卡 | 社区新包 |

## 5. 热门 ComfyUI 自定义节点（2026 末）

| 节点包 | 用途 |
|---|---|
| ComfyUI-WanVideoWrapper | Wan 高级功能、块交换/量化、HuMo/MultiTalk/ReCamMaster |
| ComfyUI-KJNodes | Resize v2、Set/Get、Grow Mask、VRAM Debug |
| rgthree-comfy | Power Lora Loader、Fast Groups Bypasser |
| ComfyUI-GGUF | 低显存量化加载（Qwen-Image 2.1 需支持新架构的分支） |
| comfyui_controlnet_aux | 姿态/深度/边缘预处理（Wan Animate / Fun Control 依赖） |
| ComfyUI Impact Pack | FaceDetailer、SEGS 分割、细节增强 |
| ComfyUI-VideoHelperSuite | Load/Save Video、合成/拆分 |
| ComfyUI-SeedVR2_VideoUpscaler | SeedVR2 官方超分节点 |
| ComfyUI-Frame-Interpolation | RIFE/FILM 补帧 |
| ComfyUI-MMAudio | 视频配音 |
| 1038lab/ComfyUI-RMBG | 抠图/分割 |
| ComfyUI Manager | pip 包，`--enable-manager` 启动 |

版本固定建议：ComfyUI 0.4x 与节点包不要同时升级；IPAdapter_plus 已近一年未更新，新工作流优先用 Qwen-Image 编辑 / FLUX Kontext。

## 6. 许可门控速查

| 场景 | 推荐 | 回避/警告 |
|---|---|---|
| 商用、零风险 | Wan 2.2、FLUX.2 Klein 4B、ACE-Step 1.5、Kandinsky SR、Qwen-Image-2512 | 回避 Qwen-Image 2.1（非商用） |
| 本地带声音/多镜头 | LTX-2.5（<$10M 免费） | 注意营收门槛 |
| 不在美/欧/英/韩、追画质 | MiniMax H3 | 地域条款 + 署名 + $20M 门槛 |
| 小显存 | FLUX 3 Klein INT8、Wan 2.2 GGUF、SeedVR2 3B Int8、ReCaVSR | — |
| Tela 全栈 | INT4/W4A8 | BUSL-1.1：<$1M 免费，禁止托管 API |
| Ideogram 4.6 出广告图 | int8_convrot | 许可允许商用**仅当年营收 <$100 万**（含用输出做广告/推广）；≥$100 万需另行授权，且不得作为 Model Service 提供 |

## 7. Tela 扩展模型（据 sfumato-ai/tela README 一手资料）

Tela 单二进制实际支持的远不止 INT4 一个 checkpoint。按引擎名选择：

| 家族 / checkpoint 关键词 | 任务 | 显存 | 说明 |
|---|---|---|---|
| `MiniMax-H3-INT4` / `INT4-W4A8` | T2V/I2V/ref2V/V2V/长视频 | 3GB 起（11.8GB 权重） | 通用 W4A8，34–43% 省显存；全 Hessian HSVDQuant + Hadamard-GPTQ |
| `MiniMax-H3-NVFP4` | 同上 | 6GB 起（12.8GB） | **仅 Blackwell sm_120/121**；配 `--quant attn=fp4` |
| `Ref2VA`（`minimax_h3_ref2va_pruned_int8_convrot`） | T2V/I2V/多参考/配音 | 3GB 起 | 主力；`--audio forced\|generate` 视频+立体声同步 |
| `FL2VA`（`minimax_h3_hybrid_fl2va_ref2va_b25`） | 首尾帧生视频 | 6GB 起 | 配 4-step turbo LoRA 最快 |
| `MiniMax-H3-Image`（`minimax_h3_image_pruned_int8_convrot`） | T2I/编辑 | 3GB 起 | 可串 `--upscaler relayvsr` 到 2K |
| `FastH3-Omni`（FastVideo） | T2V/I2V/ref2V/长视频 | 6GB 起 | 蒸馏全模态 |
| `pi-H3` / PiFlow | T2V/I2V/ref2V | 6GB 起 | `--dwd-adapter` 走 544 张量 DWD，**省掉 2.4B 视频 VAE**；`--sampler piflow --steps 4 --shift 12/3` |
| `Viggle-Remake-INT4/NVFP4` | T2V/I2V/ref2V/V2V | 3/6GB 起 | 同引擎的 Viggle 权重 |
| `Ideogram-4.6-dev`（int8_convrot / bf16） | T2I/排版/多参考编辑 | 3GB 起 | `--snapback` 零掩码换装；`--canvas/--mask/--denoise` 原生 inpaint；BF16 用 `--quant dit=bf16`。**HF 仓库需授权；ModelScope `ideogram-ai/Ideogram-4.6-dev-Comfy` 开放镜像**。配套 `text_encoders/qwen3vl_8b_int8_convrot.safetensors` + `vae/flux2-vae.safetensors` |
| `RelayVSR` / `RelayVSR-x4` | 视频超分 ×2/×4 | 3GB 起 | 1 步关键帧 INT8-ConvRot Wan2.2-5B；专治 H3 闪烁 |
| `SeedVR2` / `SeedVR2-7B` | 视频超分 ×2 | 3/16GB | 3D shifted-window NaDiT + CIELAB 色彩匹配 |
| `TaoMate-RefVSR`（`upsampler.safetensors:x2`） | 参考引导 2K 超分 | 12GB | `--latent-upscaler`，从 checkpoint 自动识别；rank-128 Ref2VA LoRA |
| `MiniMax-H3 Fun ControlNet-Union v2` | Depth/Pose/Canny 控制 | — | 放 `model_patches/`；`--controlnet <file>:1.0:0.0:1.0 --control <img\|video>` |
| `Qwen3-VL 2B/4B/8B/32B` + Plato Key | 文本编码 | 2.5–3GB | `--text-encoder` + `--plato-key` 可把 32B 编码质量压到 2B 显存 |

模型查找顺序：`$TELA_MODELS` → `$COMFYUI_MODELS`（只读）→ HF Hub 缓存（`$HF_HUB_CACHE` / `$HF_HOME/hub` / `~/.cache/huggingface/hub`）。子目录：`diffusion_models/`、`text_encoders/`、`vae/`、`loras/`、`model_patches/`、`refmods/`、`plato_keys/`、`latent_upscale_models/`。

## 8. 微调 / LoRA 效果库

Tela 用 `--lora <file>[:strength[:fold|branch|ref]]` 挂载微调。规则：`fold` 用于 INT8/BF16（权重折进基座）；`branch` 用于 INT4/NVFP4（保留独立低位分支）。`scripts/lib/models.py` 的 `LORA_DB` 给出强度与模式，`lora_for_effect()` 支持中英文效果词解析。

| 效果词（中/英） | LoRA | 用途 | 默认强度 |
|---|---|---|---|
| 写实 / realism / photographic | `MMH3-RealismSlider-V1` | 写实度滑杆 | 0.8 |
| 动作 / 打斗 / action / combat | `H3_Combat_V2` | 动作戏 | 0.7 |
| 速度 / 镜头 / motion / speed | `H3_speed_slider_1.1` | 运镜与运动幅度 | 0.8 |
| 修复 / repair / artifact-fix | `Motion_Repair_V2` | 运动伪影修复 | 0.6 |
| turbo / 4步 / 4-step | `minimax_h3_fl2v_turbo_4step_v1.2` | 首尾帧 4 步出片 | 1.0 |
| 加速 / distill | `minimax_h3_turbo_v4_step600_ema` | 通用蒸馏提速 | 1.0 |
| 一致性 / 参考 / reference | `pika_h3_flex_ref2va_v1_bf16` | 多参考融合、角色一致 | 1.0 |
| 编辑 / image-edit | `moss_image_edit_lora_rank_64_bf16` | 指令编辑 | 0.8 |
| 风格 / 质感 / style | `minimax_h3_dmad_full_dareties_v4` | 风格化增强 | 0.6 |
| 4步 / decoder-free | `pi_h3_1_5_4step_adapter` | pi-H3 DWD，省 VAE | 1.0 |
| Wan 4步 | `wan2.2_lightning_4step` | Wan 2.2 4-step | 1.0 |
| FLUX 编辑 | `flux-kontext` | 指令编辑（取代 IPAdapter） | 1.0 |

> 本机（192.168.1.19）已发现：`H3_speed_slider_1.1`、`H3_Combat_V2`、`Motion_Repair_V2`、`minimax_h3_fl2v_turbo_4step_v1.2`、`minimax_h3_turbo_v4_step600_ema`、`minimax_h3_dmad_full_dareties_v4`、`moss_image_edit_lora_rank_64_bf16` —— 无需重复下载。

**ModelScope 视频微调（ComfyUI 侧，2026-12 调研）**：`LORA_DB` 另收录 10 个社区视频效果——
`wan22_moviigen`（电影感）、`wan22_accvid_10step`（10 步加速）、`wan22_camera_pushin`（推镜）、
`ltx25_cinemagraph`（循环动图）、`h3_world_control`（角色/相机控制）、`wan22_chibi_boy_high/low`（Q版）、
`wan22_sanguo_high/low`（三国）、`ltx23_natural_camera`（自然运镜）。完整触发词、强度、高低噪配对与
下载命令见 `references/tasks/10-video-effects.md`。这些是 Wan/LTX/H3 的 ComfyUI LoRA，**不能**用 Tela `--lora` 加载。

## 9. 模型下载镜像

`huggingface.co` 在境内常被阻断；`hf-mirror.com` 与 `www.modelscope.cn` 实测本机与远端均可达（HTTP 200）。下载器 `scripts/fetch_model.py` 默认走 hf-mirror，可切 ModelScope。详见 `references/downloads.md`。
