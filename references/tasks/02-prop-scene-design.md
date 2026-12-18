# 02 · 道具与场景设计（Prop & Scene）

## Trigger
「固定道具 /  recurring set / 场景概念图 / 这支玉笛每场都要出现」。

## Input
道具/场景描述、出现镜头、与角色的互动方式。

## Steps
1. 注册资产（kind 选 `prop` 或 `scene`）：
   ```bash
   python3 {baseDir}/scripts/project.py add-asset --dir <project> \
     --id <id> --kind prop --anchor "<不可变细节：材质/刻痕/颜色值>" --seed <n> [--ref ...]
   ```
2. 道具：生成标准视图（正面/侧面/细节特写），强调可复现的几何特征。
3. 场景：生成主视角 + 反打视角 + 空镜，记录光线方向；复杂场景用 `--canvas/--mask` 控制布局。
4. 多资产同框：Tela 多参考 `--ref subject.png --ref prop.png --ref scene.png --snapback off`
   或 Qwen-Image 2.1 的 ≤10 参考图编辑。
5. 把视角与 seed 写进 `assets/ip-card-template.md` 副本，便于后续复用。

## Engine / flags
- Tela：`--ref`（可重复）、`--canvas`、`--mask <file>:feather=20`、`--snapback off`（全局融合）。
- ComfyUI：controlnet_aux（深度/线稿锁结构）、FLUX 3 Klein 多参考。

## Output
道具/场景概念图与参考图、`ip-lock.json` 条目、IP Card 副本。

## Consistency rule
道具/场景 id 进入使用它的 shot 的 `ip_refs`；anchor 含具体尺寸/材质/颜色，避免「看起来像」的漂移。

## Quality gate
见 `qa.md` Q4（道具/场景跨镜头一致）、Q5（结构合理）。场景反打与主视角的空间关系要自洽。
