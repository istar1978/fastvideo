# 04 · 故事脚本与分镜（Script & Storyboard）

## Trigger
「写脚本 / 拆镜头表 / 分镜 / storyboard / shot list / 这段剧本拆成几场」。

## Input
剧本/文案或 beat 描述；manifest（角色/道具/场景/风格 id）。

## Steps
1. 把剧本切成 beat sheet：每 beat 一句「谁在哪做什么 + 情绪/信息」。
2. **一镜一拍（one-shot-one-beat）**：每个 beat 落成一个镜头；**4–8 秒**为宜（漂移与手部错误随时长增长）。
   复杂动作（切→裹→烤）拆成多个镜头，不要塞进一条。
3. 每张 shot card 字段（模板 `templates/shot-card.md`）：
   `id, duration_sec, ip_refs[], style_id, recipe, prompt, engine_hint, camera, dialogue`，
   以及长片推荐字段：`action`（单一动作）、`start_state`、`end_state`、`negative`、`chain`（是否续接上一镜）、`reanchor`（是否回母版重锚）。
   prompt 顺序：**场景几何 → 稳定主体（角色块在最前）→ 一个动作链 → 一条相机路径 → 物理响应 → 保留约束**。
   - 用**起态/终态**替代模糊方向词（`left/right` 有歧义）；必要时写时间节拍（`takes four steps, pauses, looks…`）。
   - 每个镜头必须逐字含 `style.json.prompt_suffix`（冻结风格块）+ 每个 `ip_ref` 的 `anchor_phrase`。
   - 写正面状态；`negative` 用简短内容/缺陷词（≤5）。
   - **对白/音效按社区 H3 写法**（见 `references/minimax-h3-prompt-techniques.md`）：对白用明文引号 + 说话人
     （`CHAR: "…"`），卡点才叠加 `<d>[Language] …</d>`；猫叫/音效写独立祈使句（`Add a soft "meow."`），
     不只在 soundscape 罗列；结尾可加 `Hard constraints:` 名词短语块（不换装/不重复/不变形）。
   - **每镜同开头是缺陷**：时间码块里只写承接态（`start_state` = 上一镜终态），起手动作全片只出现一次。
4. 写入 manifest：
   ```bash
   python3 {baseDir}/scripts/project.py add-shot --dir <project> \
     --id s001 --duration 6 --ip-refs char_a,prop_b --recipe action \
     --engine tela --action "picks up the knife" \
     --start-state "whole yam on the board" --end-state "yam sliced into rib-sized pieces" \
     --chain false --negative "extra fingers, morphing" \
     --prompt "<英文镜头提示词，含 anchor 与 style suffix>"
   ```
5. **关键帧先行（成本最低的修法）**：先逐镜出静帧关键帧（首帧 + 可选尾帧/中间关键帧），
   用参考图/设定图审核构图与身份；问题在静帧阶段改（成本约视频的 1/15–1/20）。
   关键帧宜 ≤3–4 张（过多掉指令遵循）；首尾帧须同身份、同光照色温、无极端透视跳变、相关但不同。
6. 多镜头故事板：Tela `tela render --shots @board.json`（board.json 为镜头数组）；
   或 ComfyUI 逐工作流提交（`comfy_run.py`）。
7. 时长校验：各 shot 的 `duration_sec` 之和应≈manifest.duration_sec（±1 个镜头误差）。
8. 交付生成前跑 `prompt_lint.py` 与 `ip_consistency.py --strict-anchor`。

## Engine / flags
- Tela：`--shots @board.json`、`--frames`（帧数≈时长×fps，取 4n+1）、`--size`、`--ref`。
- ComfyUI：LTX-2.5 multishot / Wan 2.2，经 `comfy_run.py` 提交。

## Output
beat sheet、shot cards、分镜帧（关键帧）、`shot-list.csv`、`manifest.shots`。

## Consistency rule
每张 shot card 必须携带 `ip_refs` 与唯一 `style_id`；台词单独字段便于逐字对齐；
续接链 `chain` 连续 ≤2 段，超限设 `reanchor: true`。连续性台账见 `03-ip-assets.md`。

## Quality gate
见 `qa.md` Q6（节奏/时长）、Q7（镜头衔接）、Q19（prompt lint，零 error）。`project.py validate` 通过后再进入生成。
