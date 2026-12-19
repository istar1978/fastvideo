---
name: av-studio
version: 1.0.0
description: |
  端到端的「本地专业音视频制片」编排 skill。把一句话需求变成一条成片：用本机/内网 GPU 上的
  Tela（单二进制 MiniMax-H3 / Ideogram / RelayVSR 推理）与 ComfyUI（Wan 2.2 / LTX-2.5 /
  SeedVR2 / ACE-Step），不依赖付费云 API。能力覆盖：智能拆解需求、角色设计、道具/场景设计、
  IP 资源管理（跨镜头一致性）、故事脚本与分镜、影片风格/调色、音视频剪辑与配音配乐、
  视频超分到 4K。自动检测 GPU/CUDA/RAM/磁盘与已装组件，按设备能力只出「建议」或经确认后
  部署合适的模型/量化/工作流/资源包；自动抓取社区与网络最新流行的音视频/图像工具、模型、
  内容平台热点。探测本地与内网 192.168.1.19。
  Use when asked to 做视频/短片/短剧/广告片/宣传片、视频生成、角色设计、人物设定、
  道具设计、场景设计、IP 一致性、分镜、故事脚本、剧本、影片风格、调色、镜头感、
  剪辑、配音、配乐、字幕、视频超分、4K、超分辨率、**微调/LoRA 效果（写实、动作、turbo、
  角色一致性、风格化、电影感、运镜、cinemagraph、Q版）**、**下载模型（hf-mirror / ModelScope）**，或提到 Tela / ComfyUI /
  MiniMax H3 / Ideogram 4.6 / Viggle / FastH3 / pi-H3 / ControlNet / Plato Key /
  Wan 2.2 / LTX-2.5 / FLUX / SeedVR2 / RelayVSR / ACE-Step，以及 video production,
  storyboard, look development, A/V editing, super-resolution, character consistency,
  LoRA, fine-tune, download model, hf-mirror, ModelScope。
  即使没说「skill」「pipeline」也要触发。
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Glob
  - Grep
  - WebSearch
  - WebFetch
metadata:
  license: Apache-2.0
  requires:
    bins: [bash, python3, ssh, scp, ffmpeg, ffprobe, curl]
    optional: [tela, comfyui, nvidia-smi, jq, git]
  runtimes: [claude-code]
---

## av-studio

**本地音视频制片编排器。** 负责把需求拆成可执行的制片任务、管理跨镜头一致性、驱动本地生成与剪辑；
不训练模型、不调用付费云 API、不擅自下载多 GB 模型。

`{baseDir}` = 本文件所在目录。所有脚本为 `{baseDir}/scripts/*.py`，只用 Python 标准库（零依赖）。

---

## 0. 启动探测（每次调用先做）

```bash
python3 {baseDir}/scripts/detect_env.py --cached
```

读取 `data/env.json`（超过 24h 或加 `--refresh` 时重探）。输出本机 GPU 架构/显存、CUDA、RAM、磁盘、
ffmpeg、Tela/ComfyUI 是否已装、模型根目录，以及内网 192.168.1.19 的 SSH 可达性（BatchMode，不会卡住）。
把结果记为 `$CTX`。

- 无 CUDA GPU 且远端不可达：**仍可做**拆解/脚本/分镜/风格/IP 管理/ffmpeg 剪辑/热点摘要，但生成类步骤
  明确告知「当前只有规划能力」。
- 远端可达但无凭据：只出建议，不谎报部署成功。

---

## 1. 意图路由

| 用户信号 | 读这个 playbook | 主要工具 |
|---|---|---|
| 做片子/短片/广告、一句模糊 brief | `references/tasks/00-decompose.md` | `scripts/project.py` |
| 设计角色/主角/人物设定 | `references/tasks/01-character-design.md` | Tela `--ref/--seed/--lora`、FLUX 3、`ip_consistency.py` |
| 道具/固定场景/取景地 | `references/tasks/02-prop-scene-design.md` | 同上 + `--canvas/--mask` |
| 保持同一 IP/一致性/别换脸 | `references/tasks/03-ip-assets.md` | `ip_consistency.py check` |
| 脚本/剧本/分镜/镜头表 | `references/tasks/04-storyboard.md` | Tela `--shots`、ComfyUI |
| 风格/调色/镜头感/质感 | `references/tasks/05-look-development.md` | style bible + controlnet + LUT |
| 剪辑/合成/配音/配乐/字幕 | `references/tasks/06-av-editing.md` | `edit_assemble.py`（ffmpeg）、ACE-Step 1.5 / MMAudio |
| 超分/4K/修复 H3 闪烁 | `references/tasks/07-super-resolution.md` | Tela `--upscaler`、SeedVR2 / RelayVSR / ReCaVSR |
| 检测设备/部署/最新热点/有什么新模型 | `references/tasks/08-trends-and-deploy.md` | `detect_env.py`、`select_models.py`、`deploy.py`、`trend_fetch.py` |
| 微调效果/LoRA（写实、动作、turbo、一致性、风格化）/换 checkpoint 家族 | `references/tasks/09-fine-tunes-and-downloads.md` | `LORA_DB`、`tela_run.py --lora-effect`、`fetch_model.py` |
| ModelScope 视频效果（电影感、运镜、推镜、cinemagraph、Q版、三国、角色/相机控制） | `references/tasks/10-video-effects.md` | `fetch_model.py --search/--family`、`LORA_DB`（Wan/LTX/H3） |
| 下载模型/镜像/hf-mirror/ModelScope/找不到权重 | `references/tasks/09-fine-tunes-and-downloads.md` | `fetch_model.py --probe/--list/--execute` |
| 长片/多镜头一致性差、风格漂移、角色/动物突变、动作失真、闪烁/接缝/卡帧 | `references/long-video-playbook.md` | `prompt_lint.py`、`qa_video.py`、`ip_consistency.py` |
| 镜头衔接/因果链/角色状态演进/道具台账/场景光照变化 | `references/long-video-playbook.md` §7 | manifest continuity 字段、Tela `--ref/--extend`、ComfyUI IP-Adapter/ControlNet |
| Tela 逐镜精确接续/每镜同开头/音频嘶声/跨镜响度不一/拼接成片 | `references/long-video-playbook.md` §8 | `--first-frame` 末帧续接、正确 audio VAE 常量、loudnorm two-pass + 48kHz 拼接 |
| 对白/台词/猫叫/音效没生成、时间码分镜、卡点、每镜同开头、社区 H3 提示词写法 | `references/minimax-h3-prompt-techniques.md` | 明文引号对白 + 独立音效句、时间码块、Hard constraints、`--audio generate`/`--dub` |

**组合意图**：按上表多路由叠加，但 00 拆解永远是第一步；所有下游步骤都读同一个 `manifest.json`。

---

## 2. 引擎选择（启动探测后按 `$CTX` + 许可决定）

| 条件 | 引擎 | 理由 |
|---|---|---|
| Tela 已装、CUDA≥12.8、任务∈{T2I,I2I,T2V,I2V,ref2v,V2V,dub,long-video,storyboard,upscale} | Tela `tela render` | 单二进制、零 Python、最快 |
| 角色一致性镜头、要精细 controlnet/lora/GGUF | ComfyUI | 节点生态（WanVideoWrapper / controlnet_aux / KJNodes） |
| 商业项目、许可零风险 | Wan 2.2 / FLUX.2 Klein 4B / ACE-Step 1.5 / Kandinsky SR | Apache/MIT，避开非商用与地域条款 |
| 本地无 GPU 但 192.168.1.19 可达 | 经 `lib/remote.py` 远端执行 | 本地只规划 |
| 素材装配/配音/mux | ffmpeg（`edit_assemble.py`） | 确定性、不需 GPU |

硬件→模型映射与硬门控见 `references/environment.md`；完整事实表见 `references/model-catalog.md`。

---

## 3. 标准制片流水线（8 阶段）

```
brief → [00 拆解] → manifest.json + shot-list.csv
      → [01/02/03 设计+IP] → 角色/道具/场景设定图 + ip-lock.json（跨镜头锚点）
      → [04 脚本分镜] → beat sheet + shot cards + 分镜帧
      → [05 风格] → style-bible.md + style.json（单一 style_id）
      → [生成] → tela render / comfy_run.py（逐镜头，写 provenance.jsonl）
      → [07 超分] → RelayVSR / SeedVR2 / ReCaVSR / LTX Tiled Fusion
      → [06 剪辑] → edit.json → ffmpeg 装配 + 配音配乐 + 字幕 + 响度
      → 交付
```

每个阶段的输入输出、flags、质量门见对应 playbook；质量门统一在 `references/qa.md`。

---

## 4. Golden rules（必须遵守）

1. **先探测再选模型** — 没有新鲜 `env.json` 就不选模型；显存决定模型与量化，不是偏好决定。
2. **IP 先行** — `ip-lock.json` 未登记 seed+lora+ref hash+anchor 词前，不得生成重复角色的镜头。
3. **每次生成写 provenance** — model/seed/prompt/ref hash 追加到 `data/provenance.jsonl`；复现与回滚靠它。
4. **默认 dry-run** — `select_models.py` 只出计划；`deploy.py --apply --confirm <token>` 才真正安装；多 GB 下载永远二次确认。
5. **许可门控** — 商业用途自动屏蔽 Qwen-Image 2.1（非商用），警告 MiniMax H3 地域限制、Tela <$1M、LTX-2.5 <$10M；需用户显式 override。
6. **热点仅作建议** — 不因一份热点摘要就替换进行中项目已 pin 的模型。
7. **资源安全** — 下载前检查磁盘 ≥1.5× 体积；断点续传 + sha256；绝不覆盖已有模型。
8. **远端如实** — SSH 不可达就说「仅建议」；绝不谎报部署成功。
9. **镜像优先** — `huggingface.co` 实测被阻断；下载默认 `hf-mirror.com`，备选 `www.modelscope.cn`，
   先 `--probe` 再下；绝不默认直连 HF。
10. **精度匹配 LoRA** — INT8/BF16 用 `:fold`，INT4/NVFP4/W4A8 用 `:branch`；`--steps` 与 `--knots` 互斥。
11. **效果归位** — H3/Ideogram 微调走 Tela `--lora`；Wan/LTX 社区效果走 ComfyUI `LoraLoaderModelOnly`，
    Wan 2.2 A14B 的高/低噪 LoRA 必须成对加载，触发词与强度写进 shot card 的 `recipe`。
12. **关键帧先行** — 每镜先出静帧关键帧（首帧/可选尾帧）并审核，再动画；问题在静帧阶段改最便宜。
13. **一镜一拍** — 每镜只放一个动作节拍 + 至多一条运镜；4–8s；复杂动作拆镜，不塞进一条。
14. **冻结块逐字复用** — `style.json.prompt_suffix`（风格块）与角色 `anchor_phrase`（身份块）逐字进每镜 prompt；负向词分「风格锁 / 缺陷锁」两组各 ≤5 词。
15. **双锚定 + 重锚定** — 续接时同时给「上一段末帧」+「原始参考」；同一来源链最多连续 2 段（硬上限 3）；跨场景/漂移回母版重锚定。
16. **逐段 QA** — 生成后跑 `qa_video.py`（闪烁/卡帧/接缝）与 `prompt_lint.py`；超阈值局部返工；同一镜失败 3 次先简化镜头契约。
17. **状态台账** — 每镜声明 `character_states`（emotion/pose/clothing）与 `prop_states`（intact→cut→broken 单调递进）；同场景内不可回退，回退 = 换场景或标记 transition；`time_of_day` 同场景内不可变，变则 dissolve 或换场景。

---

## 5. 参考索引（按需读，不要一次全读）

| 文件 | 何时读 |
|---|---|
| `references/schemas.md` | 需要构造/校验 manifest、shot、ip-lock、style、edit、env、deploy-plan JSON 时 |
| `references/model-catalog.md` | 选模型、查量化/显存/许可/下载源时 |
| `references/engines/tela.md` | 构造 `tela render`/`serve`/`doctor`/`quantize`/`refmod` 命令时 |
| `references/engines/comfyui.md` | 提交/轮询 ComfyUI 工作流、取回产物时 |
| `references/environment.md` | 解释 env.json、VRAM→模型映射、三档部署模式时 |
| `references/deployment.md` | 真正部署到 192.168.1.19 时（SSH runbook） |
| `references/trends.md` | 抓热点、配源注册表、缓存策略时 |
| `references/qa.md` | 每阶段出口质量门 |
| `references/long-video-playbook.md` | 长片风格/角色/动作/接缝/闪烁/音频的根因与修复；§7 跨镜连续性（Tela/ComfyUI 原生方案）；§8 Tela 逐镜精确接续 SOP（`--first-frame`/audio VAE 常量/响度统一/拼接） |
| `references/minimax-h3-prompt-techniques.md` | 社区 H3 提示词技巧（时间码分镜、明文对白/音效句、Hard constraints、@ref 卡点、反重复模式）；对白/猫叫/音效没生成时读 |
| `references/tasks/*.md` | 命中第 1 节路由时 |
| `references/downloads.md` | 下载模型、选镜像、查 repo 映射、落盘路径时 |
| `references/tasks/10-video-effects.md` | ModelScope 视频微调：效果发现、触发词、Wan 高低噪配对、ComfyUI 用法 |
| `references/model-catalog.md` 第 7–9 节 | 选 Tela 扩展模型、查微调效果、查镜像时 |
| `assets/project-template/*`、`templates/*` | 初始化项目、写分镜/镜头卡时 |
