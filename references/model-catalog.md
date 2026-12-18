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
