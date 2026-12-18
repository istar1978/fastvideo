# 热点源注册表与获取策略

## 分工：原生工具 vs 脚本

| 需求 | 机制 | 说明 |
|---|---|---|
| 「现在社区/网上流行什么」的即时回答 | **原生 `WebSearch` / `WebFetch`** | 带 `freshness`（d/m）过滤，对下表源查询，由 Claude 综合成摘要。最灵活，无需脚本。 |
| 可复现、可定时的结构化摘要 | `scripts/trend_fetch.py` | 抓可结构化的 feed/API，归一化去重排序，写 `data/trends-cache.json`（TTL 72h）。 |
| 「这个新东西我能跑吗」 | `trend_fetch.py` → `lib/models.py` 缺口分析 | 用 env.json 的 VRAM/CUDA 与模型需求比对，标注「需 40GB / 你 24GB → 跳过」。 |

**远端 192.168.1.19 只有 SSH、很可能无外网**：热点一律在本地抓取，再随部署传到远端。
不要让远端 WebFetch；SKILL.md 已明确说明。

## 结构化源（脚本用）

| 源 | 类型 | URL | 覆盖 |
|---|---|---|---|
| Tela releases | Atom | `https://github.com/sfumato-ai/tela/releases.atom` | 引擎新版本/新任务 |
| ComfyUI releases | Atom | `https://github.com/comfyanonymous/ComfyUI/releases.atom` | 核心节点/原生工作流 |
| arXiv cs.CV | RSS | `https://export.arxiv.org/rss/cs.CV` | 新论文（视频/图像/超分） |
| HuggingFace trending | JSON API | `https://huggingface.co/api/models?sort=trendingScore&direction=-1&limit=30` | 热门模型权重 |

脚本对网络失败容错：记录 `errors[]` 而不中断，产出「部分摘要」并诚实说明。

## 原生 WebSearch 建议查询（一次性摘要）

按领域分别查，带 `freshness` 过滤：
- 模型/工具：`ComfyUI new video model workflow 2026` / `MiniMax H3 Tela update` / `Wan 2.2 LTX-2.5 SeedVR2 release`
- 自定义节点：`ComfyUI custom node trending video audio` / `site:github.com ComfyUI video upscale node`
- 内容平台热点：`B站 AI视频 热门 工作流` / `抖音 AI短剧 爆款 风格`（这些平台无稳定 API，靠搜索）
- 许可变更：`model license commercial update 2026`

## 使用规则

1. **热点仅作建议**：不要把进行中项目已 pin 的模型换成「刚看到的新模型」，除非用户同意。
2. **许可优先**：新模型即使很火，也要过 `license_status()` 门控；非商用模型不得进商用项目。
3. **硬件优先**：缺口分析里 `fits=false` 的直接跳过，别推荐下载跑不动的东西。
4. **时效**：缓存 >72h 提示刷新；模型发布节奏极快（图像约每 9 周一代），下载前以模型卡为准。
