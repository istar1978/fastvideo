# 04 · 故事脚本与分镜（Script & Storyboard）

## Trigger
「写脚本 / 拆镜头表 / 分镜 / storyboard / shot list / 这段剧本拆成几场」。

## Input
剧本/文案或 beat 描述；manifest（角色/道具/场景/风格 id）。

## Steps
1. 把剧本切成 beat sheet：每 beat 一句「谁在哪做什么 + 情绪/信息」。
2. 每个 beat 落成 shot card（模板 `templates/shot-card.md`），字段：
   `id, duration_sec, ip_refs[], style_id, recipe, prompt, engine_hint, camera, dialogue`。
   `recipe` 用镜头语汇（可挂 `shot-recipes` skill 的配方卡：establishing/dialogue/reveal/action/...）。
3. 写入 manifest：
   ```bash
   python3 {baseDir}/scripts/project.py add-shot --dir <project> \
     --id s001 --duration 5 --ip-refs char_a,prop_b --recipe establishing \
     --engine tela --prompt "<英文镜头提示词，含 anchor 与 style suffix>"
   ```
4. 分镜帧（可选）：用角色/场景设定图当 `--ref`，逐镜头出关键帧。
5. 多镜头故事板：Tela `tela render --shots @board.json`（board.json 为镜头数组）；
   或 ComfyUI 逐工作流提交（`comfy_run.py`）。
6. 时长校验：各 shot 的 `duration_sec` 之和应≈manifest.duration_sec（允许 ±1 个镜头误差）。

## Engine / flags
- Tela：`--shots @board.json`、`--frames`（帧数≈时长×fps，取 4n+1）、`--size`。
- ComfyUI：LTX-2.5 multishot / Wan 2.2，经 `comfy_run.py` 提交。

## Output
beat sheet、shot cards、分镜帧、`shot-list.csv`、`manifest.shots`。

## Consistency rule
每张 shot card 必须携带 `ip_refs` 与唯一 `style_id`；台词单独字段，便于配音阶段逐字对齐。

## Quality gate
见 `qa.md` Q6（节奏/时长）、Q7（镜头衔接）。`project.py validate` 通过后再进入生成。
