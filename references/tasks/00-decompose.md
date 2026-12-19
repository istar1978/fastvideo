# 00 · 智能拆解（Decompose）

## Trigger
「做个片子 / 广告 / 短片 / 短剧 / 宣传片」或任何模糊的一句话 brief。

## Input
用户的原始描述（可能缺时长、画幅、语言、风格）。

## Steps
1. **先跑启动探测**（SKILL.md 第 0 节），拿到 `$CTX`（GPU / 组件 / 许可上下文）。
2. 只问**阻塞性**问题（一次问完，不要挤牙膏）：
   - 时长与画幅（默认 30s / 16:9）
   - 语言与是否商用（决定许可门控）
   - 交付规格（分辨率/fps/是否要字幕）
   - 是否已有 IP 素材（角色/产品图/Logo）
3. 把 brief 拆成可执行单元：角色、道具、场景、脚本节拍、镜头、风格、音频、超分。
4. 初始化项目：
   ```bash
   python3 {baseDir}/scripts/project.py init --dir <project> \
     --logline "<一句话>" --duration 30 --resolution 1920x1080 --fps 24 \
     --language zh [--commercial] --style-id style_001
   ```
5. 估算依赖与成本：用 `select_models.py`（读 env + 可选 manifest）给出模型/下载体积/磁盘可行性；
   **只出计划，不下载**。
6. `python3 {baseDir}/scripts/project.py validate --dir <project>` 确认骨架合法。
7. **长片计划（>15s / 多镜头）必读 `references/long-video-playbook.md`**：规划好
   - 风格块（style.json）与角色块（ip-lock anchor）——后续逐镜逐字复用；
   - 一镜一拍、4–8s 分镜；关键帧先行；双锚定与每 2–3 段重锚定；
   - 逐段 QA（`qa_video.py` / `prompt_lint.py`）与重生成预算（≤10%）。

## Engine / flags
本阶段不生成；只用 `project.py` 与 `select_models.py`。

## Output
`<project>/manifest.json`（唯一事实源）+ `shot-list.csv` + `ip-lock.json` + `style.json` + `style-bible.md`，
以及一份「依赖/下载体积/磁盘」估算。

## Consistency rule
所有下游阶段只认这个 manifest；不在别处另建镜头表。新增资产/镜头一律走 `project.py add-asset` /
`add-shot`，保证 schema 与交叉引用一致。

## Quality gate
`project.py validate` 通过；无未登记的 `ip_refs`；商业标志已正确设置（影响许可门控）。见 `qa.md` Q1。
