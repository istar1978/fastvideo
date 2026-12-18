# av-studio — 本地专业音视频制片 Agent Skill

把一句话需求变成一条成片的 Claude Code Skill，全部基于本地/内网 GPU，不依赖付费云 API。

## 能力

- **智能拆解**：brief → manifest + 镜头表 + 依赖/成本估算
- **角色 / 道具场景设计**：设定图 + 关键帧，跨镜头锚点写入 `ip-lock.json`
- **IP 资源管理**：机器校验每个镜头的 refs / seed / lora / anchor 词一致性
- **故事脚本 / 分镜**：脚本 → beat sheet → shot cards → 分镜帧
- **影片风格**：单一 `style_id` 贯穿 prompt 后缀 + controlnet + LUT
- **音视频剪辑**：ffmpeg 时间线装配、配音（MMAudio / `--dub`）、配乐（ACE-Step 1.5）、字幕、响度归一化
- **视频超分**：RelayVSR（修 H3 闪烁）/ SeedVR2 / ReCaVSR / LTX-2.5 Tiled Fusion（4K/8K）
- **环境自适应**：探测 GPU/CUDA/RAM/磁盘/已装组件，按设备能力 recommend 或（经确认）apply 部署
- **热点获取**：本机 WebSearch/WebFetch + `trend_fetch.py`，含 VRAM/许可缺口分析

## 引擎

- **Tela**：零 Python 单二进制，MiniMax-H3 视频/音频/16MP 静图、Ideogram 4.6、RelayVSR/SeedVR2 超分
- **ComfyUI**：Wan 2.2 / LTX-2.5 / HunyuanVideo 1.5 / FLUX 3 Klein / SeedVR2 / ACE-Step 1.5 等节点生态
- **ffmpeg**：确定性剪辑装配，不需 GPU

许可默认倾向 Apache/MIT；商业用途自动屏蔽非商用模型并给出警告。

## 安装

```bash
# 本地
cp -R . ~/.claude/skills/av-studio

# 远端（192.168.1.19，需 SSH 凭据）
scp -r . user@192.168.1.19:~/.claude/skills/av-studio
```

## 快速自检（无需 GPU / 网络）

```bash
python3 scripts/selftest.py          # 决策表 + schema + IP 一致性负例
python3 scripts/detect_env.py        # 本机只读探测报告
python3 scripts/select_models.py     # 只出部署计划，不改系统
```

## 部署三档

| 档 | 命令 | 行为 |
|---|---|---|
| detect | `detect_env.py` | 只探测，启动默认 |
| recommend | `select_models.py` | 出计划与命令，默认，零系统改动 |
| apply | `deploy.py --apply --confirm <token>` | 真正下载/安装，需显式确认 + 凭据 |

## 目录

见 `SKILL.md` 第 5 节参考索引。编排代码 Apache-2.0；各模型权重许可见 `references/model-catalog.md`，运行时按许可门控。
